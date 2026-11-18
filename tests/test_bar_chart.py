import unittest
from urllib.parse import parse_qs, urlsplit

import requests

from intermine import bar_chart
from tests.http_mock import HTTPTestCase


class BarChartHTTPTest(HTTPTestCase):
    def test_save_token_uses_secure_discovery(self):
        self.queue_json({"instance": {"url": "https://mine.example/mine"}})
        self.queue_json({"queries": {}})
        self.assertIsNone(bar_chart.save_mine_and_token("flymine", "secret"))
        discovery, account = self.sent
        self.assertEqual(
            discovery.url, "https://registry.intermine.org/service/instances/flymine"
        )
        self.assertNotIn("Authorization", discovery.headers)
        self.assertNotIn("secret", account.url)
        self.assertEqual(account.headers["Authorization"], "Token secret")

    def test_save_token_rejects_insecure_instance(self):
        self.queue_json({"instance": {"url": "http://mine.example/mine"}})
        with self.assertRaises(ValueError):
            bar_chart.save_mine_and_token("flymine", "secret")
        self.assertEqual(len(self.sent), 1)

    def test_save_token_propagates_http_failure(self):
        self.queue_json({"instance": {"url": "https://mine.example/mine"}})
        self.queue_json({}, status=401)
        with self.assertRaises(requests.HTTPError):
            bar_chart.save_mine_and_token("flymine", "secret")

    def test_query_encodes_xml_and_returns_rows(self):
        self.queue_json({"instance": {"url": "https://mine.example/mine"}})
        self.queue_json({"queries": {}})
        bar_chart.save_mine_and_token("flymine", "secret")
        self.queue_text("gene1\tvalue1\ngene2\tvalue2\n")
        xml = '<query name="a&amp;b/#"/>'
        self.assertEqual(
            bar_chart.get_query(xml), [["gene1", "value1"], ["gene2", "value2"], ""]
        )
        self.assertEqual(parse_qs(urlsplit(self.sent[-1].url).query), {"query": [xml]})
        self.assertTrue(self.options[-1].get("timeout"))


if __name__ == "__main__":
    unittest.main()
