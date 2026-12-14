import json
import math
import os
import re
import time
import urllib.request

from aitta_generator import (AittaGenerationError, AittaGenerator,
                             DEFAULT_ENV_PATH, _MAX_RESPONSE_BYTES,
                             _read_root_env)

_ENV_KEYS = ('LLM_PROVIDER', 'LLM_MODEL', 'SNOWFLAKE_ACCOUNT_HOST',
             'SNOWFLAKE_PAT', 'SNOWFLAKE_WAREHOUSE', 'SNOWFLAKE_ROLE')
_CONFIG_ERROR = 'Invalid Snowflake provider configuration'


def configured_snowflake_generator():
    values = _read_root_env(DEFAULT_ENV_PATH, _ENV_KEYS, _CONFIG_ERROR)
    values.update(
        {key: os.environ[key] for key in _ENV_KEYS if key in os.environ})
    provider = values.get('LLM_PROVIDER', 'aitta').strip().lower()
    if provider == 'aitta':
        return None
    if provider != 'snowflake':
        raise ValueError('LLM_PROVIDER must be aitta or snowflake')
    return SnowflakeGenerator(values.get('SNOWFLAKE_PAT', ''),
                              values.get('SNOWFLAKE_ACCOUNT_HOST', ''),
                              values.get('LLM_MODEL', ''),
                              warehouse=values.get('SNOWFLAKE_WAREHOUSE',
                                                   'COMPUTE_WH'),
                              role=values.get('SNOWFLAKE_ROLE'))


class SnowflakeGenerator(AittaGenerator):
    """Adapt Snowflake SQL API completions to the feedback reply shape."""

    provider_id = "snowflake"

    def __init__(self, api_key, host, model, *,
                 warehouse='COMPUTE_WH', role=None, timeout=120,
                 opener=None):
        if (not re.fullmatch(
                r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*'
                r'\.snowflakecomputing\.com', host, re.I)
                or not re.fullmatch(r'[a-zA-Z0-9._-]+', model)
                or not warehouse or role == ''
                or api_key.startswith('<')):
            raise ValueError(_CONFIG_ERROR)
        try:
            super().__init__(api_key, f'https://{host}', model, timeout,
                             opener)
        except ValueError:
            raise ValueError(_CONFIG_ERROR) from None
        self._endpoint = f'https://{host}/api/v2/statements'
        self._warehouse = warehouse
        self._role = role

    def _sql_payload(self, body):
        if body['model'] != self._model:
            raise ValueError('Model does not match configuration')
        messages = body['messages']
        if any(m['role'] not in ('system', 'user', 'assistant')
               or not isinstance(m['content'], str) for m in messages):
            raise ValueError('Unsupported messages')
        prompt = (messages[0]['content']
                  if len(messages) == 1
                  and messages[0]['role'] == 'user'
                  else '\n\n'.join(
                      f"{m['role'].title()}:\n{m['content']}"
                      for m in messages))
        options = dict(body.get('model_parameters', {}))
        options.update({key: body[key]
                        for key in ('temperature', 'top_p', 'max_tokens',
                                    'guardrails') if key in body})
        if set(options) - {'temperature', 'top_p', 'max_tokens',
                           'guardrails'}:
            raise ValueError('Unsupported model parameters')
        fmt = body.get('response_format')
        if fmt == {'type': 'json_object'}:
            prompt += ('\n\nReturn only one valid JSON object, '
                       'without Markdown.')
            fmt = None
        elif fmt is not None and fmt.get('type') == 'json_schema':
            fmt = {'type': 'json',
                   'schema': fmt['json_schema']['schema']}
        elif fmt is not None and not (
                fmt.get('type') == 'json'
                and isinstance(fmt.get('schema'), dict)):
            raise ValueError('Unsupported response format')
        args = [f"model => '{self._model}'", 'prompt => ?']
        values = [prompt]
        if options:
            args.append('model_parameters => PARSE_JSON(?)::OBJECT')
            values.append(json.dumps(options, allow_nan=False))
        if fmt is not None:
            args.append('response_format => PARSE_JSON(?)::OBJECT')
            values.append(json.dumps(fmt, allow_nan=False))
        args.extend(('show_details => TRUE', 'return_error_details => TRUE'))
        payload = {
            'statement': f"SELECT AI_COMPLETE({', '.join(args)}) "
                         'AS RESPONSE',
            'timeout': max(1, math.ceil(self._timeout)),
            'warehouse': self._warehouse,
            'bindings': {str(i): {'type': 'TEXT', 'value': value}
                         for i, value in enumerate(values, 1)}}
        if self._role is not None:
            payload['role'] = self._role
        return payload, options.get('max_tokens')

    def _sql_request(self, url, deadline, payload=None):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Snowflake request deadline exceeded')
        request = urllib.request.Request(
            url,
            data=(None if payload is None
                  else json.dumps(payload).encode('utf-8')),
            headers={
                'Authorization': f'Bearer {self._api_key}',
                'X-Snowflake-Authorization-Token-Type':
                    'PROGRAMMATIC_ACCESS_TOKEN',
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'User-Agent': 'research-app/1.0'})
        response = self._opener.open(request, timeout=remaining)
        try:
            status = response.getcode()
            raw = response.read(_MAX_RESPONSE_BYTES + 1)
        finally:
            response.close()
        if len(raw) > _MAX_RESPONSE_BYTES:
            raise ValueError('Snowflake response too large')
        return status, json.loads(raw.decode('utf-8'))

    def _request(self, body):
        try:
            payload, max_tokens = self._sql_payload(body)
            deadline = time.monotonic() + self._timeout
            status, result = self._sql_request(self._endpoint, deadline,
                                               payload)
            if status == 202:
                handle = result['statementHandle']
                if not re.fullmatch(r'[A-Za-z0-9_-]+', handle):
                    raise ValueError('Invalid statement handle')
                while status == 202:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError(
                            'Snowflake request deadline exceeded')
                    time.sleep(min(1, remaining))
                    status, result = self._sql_request(
                        f'{self._endpoint}/{handle}', deadline)
            if status != 200:
                raise ValueError('Snowflake statement failed')
            details = result['data'][0][0]
            details = (json.loads(details)
                       if isinstance(details, str) else details)
            if details.get('error') is not None:
                raise ValueError('Snowflake inference failed')
            details = details['value']
            usage = details['usage']
            if 'structured_output' in details:
                item, = details['structured_output']
                content = json.dumps(item['raw_message'],
                                     ensure_ascii=False)
            else:
                item, = details['choices']
                content = item['messages']
            if not isinstance(content, str) or not content.strip():
                raise ValueError('Snowflake returned no completion')
            finish = ('length'
                      if max_tokens is not None
                      and usage['completion_tokens'] >= max_tokens
                      else 'stop')
            return {'model': details['model'], 'usage': usage,
                    'choices': [{'finish_reason': finish,
                                 'message': {'content': content}}]}
        except Exception:
            raise AittaGenerationError(
                'Snowflake SQL inference failed') from None
