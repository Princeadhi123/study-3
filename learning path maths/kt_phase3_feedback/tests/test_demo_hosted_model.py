"""The hosted demo pins its Aitta model regardless of AITTA_MODEL."""
import contextlib
import io
import os
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

import demo_service
from replay_provider_scenarios import CaptureCache

FAKE_ENV = {"AITTA_API_KEY": "fake-aitta-test-key",
            "AITTA_BASE_URL": "https://aitta.example/v1"}
EXPECTED_ENDPOINT = "https://aitta.example/v1/chat/completions"
PINNED_MODEL = "google/gemma-4-31b-it"


def _blocked_open(self, request, timeout=None):
    raise AssertionError("network access is not allowed in this test")


class HostedModelPinTests(unittest.TestCase):
    def _run(self, env_model, end_feedback_timeout=None):
        env = dict(FAKE_ENV)
        env["AITTA_MODEL"] = env_model
        env["LLM_PROVIDER"] = "aitta"
        service = demo_service.DemoService.__new__(demo_service.DemoService)
        with tempfile.TemporaryDirectory() as tmp:
            service.root = Path(tmp)
            service.worked_example_generator = None
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(urllib.request.OpenerDirector,
                                      "open", _blocked_open), \
                    mock.patch.object(
                        demo_service, "FullFeedbackAittaGenerator",
                        wraps=demo_service.FullFeedbackAittaGenerator
                    ) as full_spy, \
                    mock.patch.object(
                        demo_service, "MidpointAittaGenerator",
                        wraps=demo_service.MidpointAittaGenerator
                    ) as midpoint_spy, \
                    mock.patch.object(
                        demo_service, "WorkedExampleAittaGenerator",
                        wraps=demo_service.WorkedExampleAittaGenerator
                    ) as worked_spy:
                service._hosted_adapters(
                    call_budget=1, timeout=120,
                    end_feedback_timeout=end_feedback_timeout)
        inners = [full_spy.call_args[0][0],
                  midpoint_spy.call_args[0][0],
                  worked_spy.call_args[0][0]]
        self.assertEqual(
            [inner._timeout for inner in inners],
            [120 if end_feedback_timeout is None else end_feedback_timeout,
             300, 120])
        for inner in inners:
            self.assertEqual(inner._model, PINNED_MODEL)
            self.assertEqual(inner._api_key, FAKE_ENV["AITTA_API_KEY"])
            self.assertEqual(inner._endpoint, EXPECTED_ENDPOINT)

    def test_stale_env_model_is_overridden(self):
        for env_model in ("google/gemma-4-31b-it", "openai/gpt-oss-120b"):
            with self.subTest(env_model=env_model):
                self._run(env_model)

    def test_end_feedback_timeout_is_independent_of_midpoint_and_worked_example(self):
        self._run("openai/gpt-oss-120b", end_feedback_timeout=300)

    def test_capture_provider_labels_preserve_capture_family(self):
        for provider_id, label in (("aitta", "Aitta"),
                                   ("snowflake", "Snowflake")):
            with self.subTest(provider_id=provider_id):
                with tempfile.TemporaryDirectory() as tmp:
                    cache = CaptureCache(Path(tmp), None)
                    adapter = mock.Mock(
                        last_metadata={"status": "completed",
                                       "provider_id": provider_id})
                    with contextlib.redirect_stdout(
                            io.StringIO()) as out:
                        reply, execution = cache.obtain(
                            "aitta_midpoint",
                            {"endpoint_sha256": "expected"},
                            lambda: {}, adapter)
                    self.assertIsNotNone(reply)
                    self.assertIn(
                        f"Captured {label} midpoint call 1: completed",
                        out.getvalue())
                    self.assertTrue(
                        execution["capture_file"].startswith(
                            "aitta_midpoint_"))
                    self.assertEqual(
                        cache.recorded_provider_id(
                            execution, "expected", provider_id),
                        provider_id)
                    self.assertIsNone(
                        cache.recorded_provider_id(
                            execution, "other", provider_id))


if __name__ == "__main__":
    unittest.main()
