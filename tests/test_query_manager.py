import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import requests

from intermine import query_manager as qm
from tests.http_mock import HTTPTestCase


class QueryManagerTest(HTTPTestCase):
    def connect(self, mine="flymine", token="secret&/#"):
        self.queue_json({"instance": {"url": "https://mine.example/mine"}})
        self.queue_json({"queries": {}})
        self.assertIsNone(qm.save_mine_and_token(mine, token))

    def test_connect_uses_https_and_token_header(self):
        self.connect(mine="fly mine&/#")
        discovery, authenticated = self.sent
        self.assertEqual(
            discovery.url,
            "https://registry.intermine.org/service/instances/fly%20mine%26%2F%23",
        )
        self.assertNotIn("Authorization", discovery.headers)
        self.assertEqual(
            authenticated.url, "https://mine.example/mine/service/user/queries"
        )
        self.assertEqual(authenticated.headers["Authorization"], "Token secret&/#")
        self.assertTrue(all(options.get("timeout") for options in self.options))

    def test_mock_named_mine_uses_normal_requests(self):
        self.connect(mine="mock")
        self.queue_json({"queries": {"actual-query": {}}})
        self.assertEqual(qm.get_all_query_names(), "actual-query")

    def test_rejects_unsafe_instance_urls_before_sending_token(self):
        urls = [
            "http://mine.example",
            "ftp://mine.example",
            "https:///missing-host",
            "https://user:pass@mine.example",
            "https://mine.example?token=other",
            "https://mine.example#fragment",
            "https://mine.example:invalid",
            "https://mine.example/\npath",
            "https://mine.example\\@other.example",
            None,
        ]
        for url in urls:
            with self.subTest(url=url):
                self.queue_json({"instance": {"url": url}})
                before = len(self.sent)
                with self.assertRaises(ValueError):
                    qm.save_mine_and_token("flymine", "secret")
                self.assertEqual(len(self.sent), before + 1)

    def test_discovery_http_failure_propagates_without_authentication(self):
        self.queue_json({"error": "unavailable"}, status=503)
        with self.assertRaises(requests.HTTPError):
            qm.save_mine_and_token("flymine", "secret")
        self.assertEqual(len(self.sent), 1)

    def test_authentication_http_failure_does_not_expose_token(self):
        self.queue_json({"instance": {"url": "https://mine.example"}})
        self.queue_json({"error": "unauthorized"}, status=401)
        with self.assertRaises(requests.HTTPError) as caught:
            qm.save_mine_and_token("flymine", "secret&/#")
        self.assertNotIn("secret", str(caught.exception))

    def test_transport_failure_does_not_expose_token(self):
        self.queue_json({"instance": {"url": "https://mine.example"}})
        self.responses.append(requests.ConnectionError("secret&/#"))
        with self.assertRaises(requests.ConnectionError) as caught:
            qm.save_mine_and_token("flymine", "secret&/#")
        self.assertNotIn("secret", str(caught.exception))

    def test_redirect_never_forwards_credentials(self):
        for target in [
            "http://mine.example/other",
            "https://other.example/queries",
            "https://mine.example/other",
        ]:
            with self.subTest(target=target):
                self.queue_json({"instance": {"url": "https://mine.example"}})
                self.queue_text("", status=302, headers={"Location": target})
                before = len(self.sent)
                with self.assertRaises(requests.HTTPError):
                    qm.save_mine_and_token("flymine", "secret")
                self.assertEqual(len(self.sent), before + 2)

    def test_get_all_query_names_and_empty_account(self):
        self.connect()
        self.queue_json({"queries": {"first": {}, "second": {}}})
        self.assertEqual(qm.get_all_query_names(), "first, second")
        self.queue_json({"queries": {}})
        self.assertEqual(qm.get_all_query_names(), "No saved queries")

    def test_get_query_encodes_filter(self):
        self.connect()
        self.queue_text("<saved-queries><query/></saved-queries>")
        self.assertEqual(
            qm.get_query("a&b/#"), "<saved-queries><query/></saved-queries>"
        )
        self.assertEqual(
            parse_qs(urlsplit(self.sent[-1].url).query),
            {"filter": ["a&b/#"], "format": ["xml"]},
        )

    def test_get_missing_query(self):
        self.connect()
        self.queue_text("<saved-queries></saved-queries>")
        self.assertEqual(qm.get_query("missing"), "No such query available")

    def test_delete_query_encodes_path(self):
        self.connect()
        self.queue_json({"queries": {"a&b/#": {}}})
        self.queue_text("", status=204)
        self.assertEqual(qm.delete_query("a&b/#"), "a&b/# is deleted")
        self.assertEqual(self.sent[-1].method, "DELETE")
        self.assertEqual(
            self.sent[-1].url,
            "https://mine.example/mine/service/user/queries/a%26b%2F%23",
        )

    def test_delete_missing_query_does_not_write(self):
        self.connect()
        self.queue_json({"queries": {}})
        self.assertEqual(qm.delete_query("missing"), "No such query available")
        self.assertTrue(all(request.method == "GET" for request in self.sent))

    def test_delete_rejects_empty_and_dot_segment_names(self):
        self.connect()
        for name in ["", ".", ".."]:
            with self.subTest(name=name):
                before = len(self.sent)
                with self.assertRaises(ValueError):
                    qm.delete_query(name)
                self.assertEqual(len(self.sent), before)

    def test_delete_http_failure_does_not_report_success(self):
        self.connect()
        self.queue_json({"queries": {"query": {}}})
        self.queue_text("", status=403)
        with self.assertRaises(requests.HTTPError):
            qm.delete_query("query")

    def test_post_uses_webservice_version_and_encodes_xml(self):
        xml = '<query name="a&amp;b/#" view="Gene.symbol"/>'
        for version, parameter in [("26\n", "xml"), ("27", "query")]:
            with self.subTest(version=version):
                self.connect()
                self.queue_text(version)
                self.queue_json({"queries": {}})
                self.queue_text("", status=200)
                self.queue_json({"queries": {"a&b/#": {}}})
                self.assertEqual(qm.post_query(xml), "a&b/# is posted")
                version_request, _, write, followup = self.sent[-4:]
                self.assertEqual(
                    version_request.url, "https://mine.example/mine/service/version/ws"
                )
                self.assertNotIn("Authorization", version_request.headers)
                self.assertEqual(write.method, "PUT")
                self.assertEqual(
                    parse_qs(urlsplit(write.url).query), {parameter: [xml]}
                )
                self.assertEqual(
                    followup.url, "https://mine.example/mine/service/user/queries"
                )

    def test_post_declined_replacement_does_not_write(self):
        self.connect()
        self.queue_text("30")
        self.queue_json({"queries": {"existing": {}}})
        output = io.StringIO()
        with patch("builtins.input", return_value="n"), redirect_stdout(output):
            self.assertIsNone(qm.post_query('<query name="existing"/>'))
        self.assertIn("Use a query name other than existing", output.getvalue())
        self.assertTrue(all(request.method == "GET" for request in self.sent))

    def test_post_http_failure_does_not_report_success(self):
        self.connect()
        self.queue_text("30")
        self.queue_json({"queries": {}})
        self.queue_text("", status=500)
        with self.assertRaises(requests.HTTPError):
            qm.post_query('<query name="new"/>')


if __name__ == "__main__":
    unittest.main()
