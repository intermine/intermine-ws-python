import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import requests

from intermine import registry
from tests.http_mock import HTTPTestCase

INSTANCE = {
    "name": "FlyMine",
    "url": "https://mine.example/mine",
    "description": "Fly data",
    "api_version": "30",
    "release_version": "48",
    "intermine_version": "4.1.0",
    "organisms": ["D. melanogaster"],
    "neighbours": ["MODs"],
}


class RegistryTest(HTTPTestCase):
    def test_version_uses_secure_discovery(self):
        self.queue_json({"instance": INSTANCE})
        self.assertEqual(
            registry.getVersion("flymine"),
            {
                "API Version:": "30",
                "Release Version:": "48",
                "InterMine Version:": "4.1.0",
            },
        )
        self.assertEqual(
            self.sent[0].url, "https://registry.intermine.org/service/instances/flymine"
        )
        self.assertTrue(self.options[0].get("timeout"))

    def test_info_prints_registry_fields(self):
        self.queue_json({"instance": INSTANCE})
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertIsNone(registry.getInfo("flymine"))
        self.assertEqual(
            output.getvalue(),
            "Description: Fly data\nURL: https://mine.example/mine\n"
            "API Version: 30\nRelease Version: 48\n"
            "InterMine Version: 4.1.0\nOrganisms: \n"
            "D. melanogaster\nNeighbours: \nMODs\n",
        )
        self.assertTrue(self.sent[0].url.startswith("https://"))

    def test_missing_instance_preserves_message(self):
        for function in [registry.getVersion, registry.getInfo, registry.getData]:
            with self.subTest(function=function.__name__):
                self.queue_json({})
                self.assertEqual(function("missing"), "No such mine available")

    def test_http_failure_is_not_misreported_as_missing_mine(self):
        self.queue_text("", status=503)
        with self.assertRaises(requests.HTTPError):
            registry.getVersion("flymine")

    def test_registry_redirect_is_rejected(self):
        self.queue_text(
            "", status=302, headers={"Location": "http://registry.example/instances"}
        )
        with self.assertRaises(requests.HTTPError):
            registry.getMines()
        self.assertEqual(len(self.sent), 1)

    def test_mines_filter_prints_matching_names_once(self):
        self.queue_json(
            {
                "instances": [
                    {
                        "name": "FlyMine",
                        "organisms": ["D. melanogaster", " D. melanogaster"],
                    },
                    {"name": "MouseMine", "organisms": ["M. musculus"]},
                ]
            }
        )
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertIsNone(registry.getMines("D. melanogaster"))
        self.assertEqual(output.getvalue(), "FlyMine\n")

    def test_mines_lists_all_or_reports_no_match(self):
        for organism, expected, result in [
            (None, "FlyMine\n", None),
            ("unknown", "", "No such mine available"),
        ]:
            with self.subTest(organism=organism):
                self.queue_json({"instances": [INSTANCE]})
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(registry.getMines(organism), result)
                self.assertEqual(output.getvalue(), expected)

    def test_data_prints_sorted_dataset_names(self):
        self.queue_json({"instance": INSTANCE})
        output = io.StringIO()
        with patch("intermine.registry.Service") as service, redirect_stdout(output):
            query = service.return_value.new_query.return_value
            query.rows.return_value = [{"name": "Zulu"}, {"name": "Alpha"}]
            self.assertIsNone(registry.getData("flymine"))
        service.assert_called_once_with("https://mine.example/mine")
        self.assertEqual(output.getvalue(), "Name: Alpha\nName: Zulu\n")
        self.assertTrue(self.sent[0].url.startswith("https://"))

    def test_malformed_dataset_is_not_silently_omitted(self):
        self.queue_json({"instance": INSTANCE})
        with patch("intermine.registry.Service") as service:
            service.return_value.new_query.return_value.rows.return_value = [{}]
            with self.assertRaises(KeyError):
                registry.getData("flymine")


if __name__ == "__main__":
    unittest.main()
