import unittest
from unittest import mock

from tests import support
from assistant import config, telemetry


class SetContentTest(unittest.TestCase):
    def setUp(self):
        support.exporter.clear()

    def _record(self, capture: bool) -> dict:
        with mock.patch.object(config, "CAPTURE_CONTENT", capture):
            with telemetry.tracer.start_as_current_span("ask") as span:
                telemetry.set_content(span, "app.question", "Quantos dias de férias eu tenho?")
        return dict(support.spans_by_name()["ask"].attributes)

    def test_production_does_not_record_content(self):
        self.assertNotIn("app.question", self._record(capture=False))

    def test_development_records_content(self):
        self.assertEqual(self._record(capture=True)["app.question"], "Quantos dias de férias eu tenho?")


class CaptureDecisionTest(unittest.TestCase):
    def test_only_development_captures(self):
        self.assertTrue(config.capture_content("development"))
        for env in ("production", "staging", ""):
            self.assertFalse(config.capture_content(env))


if __name__ == "__main__":
    unittest.main()
