"""Tests for the Snowflake SQL transport adapter (fully mocked)."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import snowflake_generator
from aitta_generator import AittaGenerationError
from snowflake_generator import (
    SnowflakeGenerator, configured_snowflake_generator)

HOST = "org-acct.snowflakecomputing.com"
MODEL = "llama3.1-70b"
KEY = "pat-token-xyz"
ENDPOINT = f"https://{HOST}/api/v2/statements"
JSON_ONLY_SUFFIX = "Return only one valid JSON object, without Markdown."


class SqlResponse:
    """Minimal response double exposing getcode/read/close."""

    def __init__(self, body=b"{}", status=200):
        self.body = body
        self.status = status
        self.closed = False

    def getcode(self):
        return self.status

    def read(self, limit=-1):
        self.read_limit = limit
        return self.body

    def close(self):
        self.closed = True


class SqlOpener:
    """Queue-based fake opener; records requests, yields canned replies."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.timeouts = []

    def open(self, request, timeout=None):
        self.requests.append(request)
        self.timeouts.append(timeout)
        if not self.replies:
            raise AssertionError("unexpected Snowflake request")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def ok_details(content='{"candidate_id": "case"}', model=MODEL,
               usage=None):
    if usage is None:
        usage = {"prompt_tokens": 40, "completion_tokens": 9,
                 "total_tokens": 49}
    return {"error": None,
            "value": {"model": model, "usage": usage,
                      "choices": [{"messages": content}]}}


def sql_body(details):
    return json.dumps({"data": [[json.dumps(details)]]}).encode("utf-8")


def handle_body(handle):
    return json.dumps({"statementHandle": handle}).encode("utf-8")


def make_generator(opener=None, **kwargs):
    return SnowflakeGenerator(KEY, HOST, MODEL, opener=opener, **kwargs)


def make_body(**overrides):
    body = {"model": MODEL,
            "messages": [{"role": "system", "content": "sys"},
                         {"role": "user", "content": "ctx"}],
            "max_tokens": 64,
            "reasoning_effort": "low"}
    body.update(overrides)
    return body


def request_payload(request):
    return json.loads(request.data.decode("utf-8"))


class SnowflakeSqlTransportTests(unittest.TestCase):
    def test_hostile_prompt_is_bound_not_interpolated(self):
        hostile = "x'); DROP TABLE sessions; --"
        opener = SqlOpener(SqlResponse(sql_body(ok_details())))
        result = make_generator(opener)._request(make_body(
            messages=[{"role": "user", "content": hostile}]))
        self.assertEqual(len(opener.requests), 1)
        request = opener.requests[0]
        self.assertEqual(request.full_url, ENDPOINT)
        payload = request_payload(request)
        self.assertNotIn(hostile, payload["statement"])
        self.assertIn("prompt => ?", payload["statement"])
        self.assertEqual(payload["bindings"]["1"],
                         {"type": "TEXT", "value": hostile})
        self.assertEqual(payload["warehouse"], "COMPUTE_WH")
        self.assertEqual(payload["timeout"], 120)
        self.assertNotIn("role", payload)
        self.assertEqual(request.get_header("Authorization"),
                         f"Bearer {KEY}")
        self.assertEqual(
            request.get_header("X-snowflake-authorization-token-type"),
            "PROGRAMMATIC_ACCESS_TOKEN")
        self.assertEqual(result["choices"][0]["message"]["content"],
                         '{"candidate_id": "case"}')

    def test_multi_message_prompt_is_labeled_by_role(self):
        opener = SqlOpener(SqlResponse(sql_body(ok_details())))
        make_generator(opener)._request(make_body())
        binding = request_payload(
            opener.requests[0])["bindings"]["1"]["value"]
        self.assertEqual(binding, "System:\nsys\n\nUser:\nctx")

    def test_model_and_payload_rejected_before_any_request(self):
        for bad_model in ("mod'el", "model;drop", "model name", ""):
            with self.subTest(bad_model=bad_model):
                opener = SqlOpener()
                with self.assertRaises(ValueError) as cm:
                    SnowflakeGenerator(KEY, HOST, bad_model,
                                       opener=opener)
                self.assertEqual(str(cm.exception),
                                 "Invalid Snowflake provider "
                                 "configuration")
                self.assertEqual(opener.requests, [])
        opener = SqlOpener()
        with self.assertRaises(AittaGenerationError):
            make_generator(opener)._request(make_body(model="other-1"))
        self.assertEqual(opener.requests, [])

    def test_polls_handle_with_bodiless_get_until_success(self):
        content = '{"a": 1}'
        usage = {"prompt_tokens": 40, "completion_tokens": 9,
                 "total_tokens": 49}
        handle = "01b1f1d1-0604-abcd-8000-0123456789ab"
        opener = SqlOpener(
            SqlResponse(handle_body(handle), status=202),
            SqlResponse(sql_body(ok_details(content, usage=usage))))
        result = make_generator(opener)._request(make_body())
        self.assertEqual(len(opener.requests), 2)
        post = opener.requests[0]
        self.assertEqual(post.full_url, ENDPOINT)
        self.assertIsNotNone(post.data)
        get = opener.requests[1]
        self.assertEqual(get.full_url, f"{ENDPOINT}/{handle}")
        self.assertIsNone(get.data)
        self.assertEqual(result["model"], MODEL)
        self.assertEqual(result["usage"], usage)
        self.assertEqual(result["choices"][0]["finish_reason"], "stop")
        self.assertEqual(result["choices"][0]["message"]["content"],
                         content)

    def test_malicious_statement_handle_stops_before_get(self):
        opener = SqlOpener(
            SqlResponse(handle_body("../etc/passwd OR 1=1"),
                        status=202))
        with self.assertRaises(AittaGenerationError):
            make_generator(opener)._request(make_body())
        self.assertEqual(len(opener.requests), 1)

    def test_completion_at_token_cap_reports_length(self):
        usage = {"prompt_tokens": 40, "completion_tokens": 64,
                 "total_tokens": 104}
        opener = SqlOpener(SqlResponse(sql_body(ok_details(
            usage=usage))))
        result = make_generator(opener)._request(
            make_body(max_tokens=64))
        self.assertEqual(result["choices"][0]["finish_reason"], "length")

    def test_options_and_json_schema_are_bound_objects(self):
        schema = {"type": "object",
                  "properties": {"a": {"type": "integer"}},
                  "required": ["a"]}
        opener = SqlOpener(SqlResponse(sql_body(ok_details())))
        gen = make_generator(opener)
        gen._request(make_body(
            model_parameters={"temperature": 0.2, "top_p": 0.9},
            response_format={"type": "json_schema",
                             "json_schema": {"name": "reply",
                                             "schema": schema}}))
        payload = request_payload(opener.requests[0])
        self.assertIn("model_parameters => PARSE_JSON(?)::OBJECT",
                      payload["statement"])
        self.assertIn("response_format => PARSE_JSON(?)::OBJECT",
                      payload["statement"])
        bindings = payload["bindings"]
        self.assertEqual(set(bindings), {"1", "2", "3"})
        # body-level keys win over model_parameters on merge.
        self.assertEqual(json.loads(bindings["2"]["value"]),
                         {"temperature": 0.2, "top_p": 0.9,
                          "max_tokens": 64})
        self.assertEqual(json.loads(bindings["3"]["value"]),
                         {"type": "json", "schema": schema})
        for binding in bindings.values():
            self.assertEqual(binding["type"], "TEXT")
        with self.assertRaises(AittaGenerationError):
            gen._request(make_body(model_parameters={"bad": 1}))
        self.assertEqual(len(opener.requests), 1)

    def test_json_object_format_adds_instruction_without_schema_arg(self):
        opener = SqlOpener(SqlResponse(sql_body(ok_details())))
        make_generator(opener)._request(make_body(
            response_format={"type": "json_object"}, max_tokens=5))
        payload = request_payload(opener.requests[0])
        self.assertNotIn("response_format", payload["statement"])
        bindings = payload["bindings"]
        self.assertEqual(set(bindings), {"1", "2"})
        self.assertTrue(
            bindings["1"]["value"].endswith(JSON_ONLY_SUFFIX))
        self.assertEqual(json.loads(bindings["2"]["value"]),
                         {"max_tokens": 5})

    def test_structured_output_is_serialized_to_content(self):
        details = {"error": None,
                   "value": {"model": MODEL,
                             "usage": {"prompt_tokens": 4,
                                       "completion_tokens": 2,
                                       "total_tokens": 6},
                             "structured_output": [
                                 {"type": "json",
                                  "raw_message": {"candidate_id": "c1",
                                                  "ok": True}}]}}
        opener = SqlOpener(SqlResponse(sql_body(details)))
        result = make_generator(opener)._request(make_body())
        content = result["choices"][0]["message"]["content"]
        self.assertIsInstance(content, str)
        self.assertEqual(json.loads(content),
                         {"candidate_id": "c1", "ok": True})

    def test_sql_error_and_empty_completion_are_sanitized(self):
        for details in (
                {"error": {"code": "1003",
                           "message": "syntax error near 'SELEC'"}},
                {"error": None, "value": {
                    "model": MODEL,
                    "usage": {"prompt_tokens": 1, "completion_tokens": 0,
                              "total_tokens": 1},
                    "choices": [{"messages": None}]}},
                {"error": None, "value": {
                    "model": MODEL,
                    "usage": {"prompt_tokens": 1, "completion_tokens": 0,
                              "total_tokens": 1},
                    "choices": [{"messages": "   "}]}}):
            with self.subTest(details=details):
                opener = SqlOpener(SqlResponse(sql_body(details)))
                with self.assertRaises(AittaGenerationError) as cm:
                    make_generator(opener)._request(make_body())
                self.assertEqual(str(cm.exception),
                                 "Snowflake SQL inference failed")
        opener = SqlOpener(SqlResponse(b"{}", status=500))
        with self.assertRaises(AittaGenerationError):
            make_generator(opener)._request(make_body())


class ConfiguredSnowflakeGeneratorTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ)
        self.env = patcher.start()
        self.addCleanup(patcher.stop)
        for name in snowflake_generator._ENV_KEYS:
            self.env.pop(name, None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def _env_path(self, text=None):
        path = Path(self.tmp.name) / "test.env"
        if text is not None:
            path.write_text(text, encoding="utf-8")
        elif path.exists():
            path.unlink()
        return path

    def _configured(self, env_path):
        with mock.patch.object(snowflake_generator, "DEFAULT_ENV_PATH",
                               env_path):
            return configured_snowflake_generator()

    def test_aitta_is_the_default_and_explicit_choice(self):
        self.assertIsNone(self._configured(self._env_path("OTHER=1\n")))
        self.assertIsNone(self._configured(
            self._env_path("LLM_PROVIDER=aitta\n")))
        self.env["LLM_PROVIDER"] = "AITTA"
        self.assertIsNone(self._configured(self._env_path()))

    def test_snowflake_values_from_root_env(self):
        path = self._env_path(
            "LLM_PROVIDER=snowflake\n"
            "SNOWFLAKE_ACCOUNT_HOST=org-acct.snowflakecomputing.com\n"
            "SNOWFLAKE_PAT=file-pat\n"
            "LLM_MODEL=file-model\n"
            "SNOWFLAKE_WAREHOUSE=FILE_WH\n"
            "SNOWFLAKE_ROLE=ANALYST\n"
            "UNRELATED_SECRET=ignored\n")
        gen = self._configured(path)
        self.assertIsInstance(gen, SnowflakeGenerator)
        self.assertEqual(gen._model, "file-model")
        self.assertEqual(gen._warehouse, "FILE_WH")
        self.assertEqual(gen._role, "ANALYST")
        self.assertEqual(gen._endpoint, ENDPOINT)

    def test_environment_wins_over_file(self):
        path = self._env_path(
            "LLM_PROVIDER=snowflake\n"
            "SNOWFLAKE_ACCOUNT_HOST=org-acct.snowflakecomputing.com\n"
            "SNOWFLAKE_PAT=file-pat\n"
            "LLM_MODEL=file-model\n"
            "SNOWFLAKE_WAREHOUSE=FILE_WH\n")
        self.env["SNOWFLAKE_WAREHOUSE"] = "ENV_WH"
        self.env["LLM_MODEL"] = "env-model"
        gen = self._configured(path)
        self.assertEqual(gen._warehouse, "ENV_WH")
        self.assertEqual(gen._model, "env-model")

    def test_warehouse_default_and_optional_role(self):
        path = self._env_path(
            "LLM_PROVIDER=snowflake\n"
            "SNOWFLAKE_ACCOUNT_HOST=org-acct.snowflakecomputing.com\n"
            "SNOWFLAKE_PAT=file-pat\n"
            "LLM_MODEL=file-model\n")
        gen = self._configured(path)
        self.assertEqual(gen._warehouse, "COMPUTE_WH")
        self.assertIsNone(gen._role)

    def test_unknown_or_incomplete_provider_config_rejected(self):
        self.env["LLM_PROVIDER"] = "other"
        with self.assertRaises(ValueError):
            self._configured(self._env_path())
        self.env["LLM_PROVIDER"] = "snowflake"
        with self.assertRaises(ValueError) as cm:
            self._configured(self._env_path())
        self.assertEqual(str(cm.exception),
                         "Invalid Snowflake provider configuration")


if __name__ == "__main__":
    unittest.main()
