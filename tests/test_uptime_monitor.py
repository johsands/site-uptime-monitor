import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from uptime_monitor import Service, check_service, load_services


class Response:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class UptimeMonitorTests(unittest.TestCase):
    @patch("uptime_monitor.urlopen", return_value=Response(200))
    def test_successful_service_is_up(self, _):
        result = check_service(Service("api", "https://api.example.com/health"), 1)

        self.assertTrue(result.is_up)
        self.assertIn("HTTP 200", result.detail)

    @patch("uptime_monitor.urlopen", side_effect=HTTPError("url", 503, "Unavailable", {}, None))
    def test_http_error_service_is_down(self, _):
        result = check_service(Service("api", "https://api.example.com/health"), 1)

        self.assertFalse(result.is_up)
        self.assertEqual(result.detail, "HTTP 503")

    @patch("uptime_monitor.urlopen", side_effect=URLError("timed out"))
    def test_network_error_service_is_down(self, _):
        result = check_service(Service("api", "https://api.example.com/health"), 1)

        self.assertFalse(result.is_up)
        self.assertEqual(result.detail, "timed out")

    def test_load_services_accepts_named_and_short_entries(self):
        with TemporaryDirectory() as directory:
            config_path = Path(directory) / "services.json"
            config_path.write_text(json.dumps({"services": [
                {"name": "API", "url": "https://api.example.com/health"},
                "https://web.example.com",
            ]}), encoding="utf-8")

            services = load_services(config_path)

        self.assertEqual(services, [
            Service("API", "https://api.example.com/health"),
            Service("https://web.example.com", "https://web.example.com"),
        ])


if __name__ == "__main__":
    unittest.main()
