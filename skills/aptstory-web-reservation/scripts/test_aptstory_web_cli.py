#!/usr/bin/env python3
"""Unit tests for aptstory_web_cli helpers (no live network)."""

from __future__ import annotations

import datetime as dt
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib import error


SCRIPT_PATH = Path(__file__).resolve().parent / "aptstory_web_cli.py"


def load_cli():
    spec = importlib.util.spec_from_file_location("aptstory_web_cli", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


cli = load_cli()


class NormalizeBaseUrlTests(unittest.TestCase):
    def test_strips_trailing_slash(self):
        self.assertEqual(
            cli.normalize_base_url("https://demo.aptstory.com/"),
            "https://demo.aptstory.com",
        )

    def test_rejects_missing_scheme(self):
        with self.assertRaises(ValueError):
            cli.normalize_base_url("demo.aptstory.com")


class DateValidationTests(unittest.TestCase):
    def test_valid_date(self):
        self.assertEqual(cli.validate_date("2026-03-10"), "2026-03-10")

    def test_rejects_non_iso_shape(self):
        with self.assertRaises(SystemExit):
            cli.validate_date("2026/03/10")

    def test_rejects_impossible_calendar_date(self):
        with self.assertRaises(SystemExit):
            cli.validate_date("2026-02-30")

    def test_date_range_order(self):
        start, end = cli.validate_date_range("2026-03-10", "2026-03-12")
        self.assertEqual((start, end), ("2026-03-10", "2026-03-12"))

    def test_rejects_inverted_range(self):
        with self.assertRaises(SystemExit):
            cli.validate_date_range("2026-03-12", "2026-03-10")

    def test_korean_relative_dates(self):
        today = dt.date(2026, 3, 10)
        self.assertEqual(
            cli.resolve_date("오늘", today=today),
            "2026-03-10",
        )
        self.assertEqual(
            cli.resolve_date("내일", today=today),
            "2026-03-11",
        )
        self.assertEqual(
            cli.resolve_date("모레", today=today),
            "2026-03-12",
        )
        self.assertEqual(
            cli.resolve_date("+3", today=today),
            "2026-03-13",
        )

    def test_english_relative_dates(self):
        today = dt.date(2026, 3, 10)
        self.assertEqual(cli.resolve_date("today", today=today), "2026-03-10")
        self.assertEqual(cli.resolve_date("tomorrow", today=today), "2026-03-11")


class CarNoTests(unittest.TestCase):
    def test_strips_spaces(self):
        self.assertEqual(cli.normalize_car_no("12 가 3456"), "12가3456")

    def test_strict_accepts_common_plate(self):
        self.assertEqual(cli.normalize_car_no("12가3456", strict=True), "12가3456")

    def test_strict_rejects_garbage(self):
        with self.assertRaises(SystemExit):
            cli.normalize_car_no("ABC", strict=True)

    def test_non_strict_allows_custom(self):
        self.assertEqual(cli.normalize_car_no("TEMP-1", strict=False), "TEMP-1")


class PhoneAndPayloadTests(unittest.TestCase):
    def test_normalize_phone(self):
        self.assertEqual(cli.normalize_phone("010-1234-5678"), "01012345678")

    def test_visit_payload(self):
        payload = cli.build_visit_payload(
            "12가3456",
            "2026-03-10",
            "2026-03-10",
            visitor_phone_no="010-1111-2222",
            memo="손님",
        )
        self.assertEqual(payload["visitorPhoneNo"], "01011112222")
        self.assertEqual(payload["memo"], "손님")


class ApiErrorParsingTests(unittest.TestCase):
    def test_as_api_error_reads_nested_message(self):
        err = cli.AptStoryClient._as_api_error(
            400, {"error": {"status": 400, "message": "bad request"}}
        )
        self.assertEqual(err.status, 400)
        self.assertEqual(err.message, "bad request")

    def test_read_json_error_fallback(self):
        http_err = error.HTTPError(
            url="https://example.com",
            code=500,
            msg="server error",
            hdrs=None,
            fp=mock.Mock(read=mock.Mock(return_value=b"not-json")),
        )
        payload = cli.AptStoryClient._read_json_error(http_err)
        self.assertEqual(payload["error"]["status"], 500)
        self.assertEqual(payload["error"]["message"], "not-json")

    def test_ensure_api_success_raises_on_embedded_error(self):
        with self.assertRaises(cli.ApiError):
            cli.ensure_api_success({"error": {"status": 403, "message": "denied"}})

    def test_ensure_api_success_raises_on_success_false(self):
        with self.assertRaises(cli.ApiError):
            cli.ensure_api_success({"success": False, "message": "nope"})


class BuildApiUrlTests(unittest.TestCase):
    def test_appends_query(self):
        client = cli.AptStoryClient(
            base_url="https://demo.aptstory.com",
            username="u",
            password="p",
        )
        url = client._build_api_url("/parking/visit", {"page": 1, "limit": 5})
        self.assertTrue(url.startswith("https://demo.aptstory.com/comExec/api/index.php"))
        self.assertIn("api_path=/v2/parking/visit", url)
        self.assertIn("page=1", url)
        self.assertIn("limit=5", url)


class ArgParseTests(unittest.TestCase):
    def test_create_visit_requires_dates(self):
        with self.assertRaises(SystemExit):
            cli.parse_args(["create-visit", "--car-no", "12가3456"])

    def test_update_visit_parses(self):
        args = cli.parse_args(
            [
                "update-visit",
                "99",
                "--car-no",
                "12가3456",
                "--start-date",
                "내일",
                "--end-date",
                "모레",
            ]
        )
        self.assertEqual(args.command, "update-visit")
        self.assertEqual(args.visit_id, 99)
        self.assertEqual(args.start_date, "내일")

    def test_update_bookmark_parses(self):
        args = cli.parse_args(
            ["update-bookmark", "7", "--car-no", "12가3456", "--title", "부모님"]
        )
        self.assertEqual(args.command, "update-bookmark")
        self.assertEqual(args.bookmark_id, 7)


class ClientJsonDecodeTests(unittest.TestCase):
    def test_invalid_json_becomes_runtime_error(self):
        client = cli.AptStoryClient(
            base_url="https://demo.aptstory.com",
            username="u",
            password="p",
        )

        class FakeResp:
            def read(self):
                return b"<html>oops</html>"

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with mock.patch.object(client.opener, "open", return_value=FakeResp()):
            with self.assertRaises(RuntimeError):
                client._api_json("GET", "/parking/settings")

    def test_empty_body_returns_empty_dict(self):
        client = cli.AptStoryClient(
            base_url="https://demo.aptstory.com",
            username="u",
            password="p",
        )

        class FakeResp:
            def read(self):
                return b""

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with mock.patch.object(client.opener, "open", return_value=FakeResp()):
            self.assertEqual(client._api_json("DELETE", "/parking/visit/1"), {})


class FormatTextTests(unittest.TestCase):
    def test_list_visits_table(self):
        text = cli.format_text(
            "list-visits",
            {
                "list": [
                    {
                        "visitId": 1,
                        "carNo": "12가3456",
                        "visitStartDate": "2026-03-10",
                        "visitEndDate": "2026-03-10",
                        "memo": "손님",
                    }
                ]
            },
        )
        self.assertIn("12가3456", text)
        self.assertIn("손님", text)


class DotEnvTests(unittest.TestCase):
    def test_load_dotenv_does_not_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text("APTSTORY_USERNAME=from-file\n", encoding="utf-8")
            with mock.patch.dict(cli.os.environ, {"APTSTORY_USERNAME": "existing"}, clear=False):
                cli.load_dotenv(path)
                self.assertEqual(cli.os.environ["APTSTORY_USERNAME"], "existing")

    def test_load_dotenv_sets_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text('APTSTORY_BASE_URL="https://demo.aptstory.com"\n', encoding="utf-8")
            with mock.patch.dict(cli.os.environ, {}, clear=False):
                cli.os.environ.pop("APTSTORY_BASE_URL", None)
                cli.load_dotenv(path)
                self.assertEqual(
                    cli.os.environ["APTSTORY_BASE_URL"],
                    "https://demo.aptstory.com",
                )


class FormatShapeTests(unittest.TestCase):
    def test_empty_list_says_none(self):
        self.assertIn("없습니다", cli.format_text("list-visits", {"data": {"list": []}}))

    def test_unknown_shape_is_shown_raw(self):
        text = cli.format_text("list-visits", {"visits": [{"id": 7}]})
        self.assertIn('"visits"', text)
        self.assertNotIn("없습니다", text)

    def test_get_visit_nested_under_data(self):
        text = cli.format_text(
            "get-visit", {"data": {"visitId": 7, "carNo": "12가3456"}}
        )
        self.assertIn("12가3456", text)


class OptionPositionTests(unittest.TestCase):
    def test_format_works_before_and_after_subcommand(self):
        for argv in (
            ["--format", "text", "list-visits"],
            ["list-visits", "--format", "text"],
        ):
            self.assertEqual(cli.parse_args(argv).format, "text")

    def test_format_defaults_to_json(self):
        with mock.patch.dict(cli.os.environ, {}, clear=True):
            self.assertEqual(cli.parse_args(["list-visits"]).format, "json")


class KoreanTodayTests(unittest.TestCase):
    def test_today_uses_kst_on_a_utc_machine(self):
        # 2026-03-09 20:00 UTC is already 2026-03-10 in Korea.
        now = cli.dt.datetime(2026, 3, 9, 20, 0, tzinfo=cli.dt.timezone.utc)
        fake = mock.Mock(wraps=cli.dt.datetime)
        fake.now.side_effect = lambda tz=None: now.astimezone(tz)
        with mock.patch.object(cli.dt, "datetime", fake):
            self.assertEqual(cli.resolve_date("오늘"), "2026-03-10")


class DryRunTests(unittest.TestCase):
    def run_main(self, argv):
        out = io.StringIO()
        with mock.patch.object(cli, "load_env_files"), mock.patch.object(
            cli.request.OpenerDirector, "open", side_effect=AssertionError("network used")
        ), contextlib.redirect_stdout(out):
            code = cli.main(argv)
        return code, json.loads(out.getvalue())

    def test_create_shows_payload_without_network_or_credentials(self):
        code, data = self.run_main(
            ["create-visit", "--car-no", "12가3456", "--start-date", "2026-03-10",
             "--end-date", "2026-03-10", "--dry-run"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(data["dryRun"])
        self.assertEqual(data["body"]["visitStartDate"], "2026-03-10")

    def test_delete_is_not_sent(self):
        _, data = self.run_main(["--dry-run", "delete-visit", "5"])
        self.assertEqual((data["method"], data["path"]), ("DELETE", "/parking/visit/5"))

    def test_rejected_for_reads(self):
        with self.assertRaises(SystemExit):
            self.run_main(["list-visits", "--dry-run"])


class EnvFileTests(unittest.TestCase):
    def test_missing_explicit_file_is_an_error(self):
        with self.assertRaises(SystemExit):
            cli.load_env_files("/nonexistent/aptstory.env")

    def test_falls_back_to_user_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "user.env"
            path.write_text("APTSTORY_USERNAME=from-user-config\n", encoding="utf-8")
            with mock.patch.object(cli, "USER_ENV_FILE", path), mock.patch.dict(
                cli.os.environ, {}, clear=False
            ):
                cli.os.environ.pop("APTSTORY_USERNAME", None)
                cli.load_env_files(None)
                self.assertEqual(
                    cli.os.environ["APTSTORY_USERNAME"], "from-user-config"
                )


class TimeoutTests(unittest.TestCase):
    def test_write_timeout_warns_to_check_before_retry(self):
        err = io.StringIO()
        env = {
            "APTSTORY_BASE_URL": "https://demo.aptstory.com",
            "APTSTORY_USERNAME": "u",
            "APTSTORY_PASSWORD": "p",
        }
        with mock.patch.dict(cli.os.environ, env), mock.patch.object(
            cli.AptStoryClient, "login"
        ), mock.patch.object(
            cli.AptStoryClient, "_api_json", side_effect=TimeoutError("timed out")
        ), contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(["delete-visit", "5"]), 1)
        self.assertIn("목록을 먼저 확인", err.getvalue())


class LoginTests(unittest.TestCase):
    def test_login_success_when_logout_marker_present(self):
        client = cli.AptStoryClient(
            base_url="https://demo.aptstory.com",
            username="u",
            password="p",
        )
        responses = iter(["login page", "ok", '<a href="/member/logout.apt">out</a>'])

        def fake_request_text(*args, **kwargs):
            return next(responses)

        with mock.patch.object(client, "_request_text", side_effect=fake_request_text):
            client.login()

    def test_login_fails_without_marker(self):
        client = cli.AptStoryClient(
            base_url="https://demo.aptstory.com",
            username="u",
            password="p",
        )
        with mock.patch.object(client, "_request_text", return_value="nope"):
            with self.assertRaises(RuntimeError):
                client.login()


if __name__ == "__main__":
    unittest.main()
