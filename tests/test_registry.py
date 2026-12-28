import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

from intermine import registry

REGISTRY_URL = "http://registry.intermine.org/service/instances"
SAMPLE_INSTANCE = {
    "instance": {
        "description": "An integrated database for Drosophila genomics",
        "url": "https://www.flymine.org/flymine",
        "api_version": "30",
        "release_version": "48 2019 October",
        "intermine_version": "4.1.0",
        "organisms": ["D. melanogaster"],
        "neighbours": ["MODs"],
    }
}
SAMPLE_INSTANCES = {
    "instances": [
        {
            "name": "FlyMine",
            "organisms": ["D. melanogaster"],
        },
        {
            "name": "XenMine",
            "organisms": [" D. melanogaster", "X. tropicalis"],
        },
        {
            "name": "YeastMine",
            "organisms": ["S. cerevisiae"],
        },
    ]
}


def _mock_response(payload):
    response = MagicMock()
    response.text = json.dumps(payload)
    return response


class RegistryTest(unittest.TestCase):

    @patch("intermine.registry.requests.get")
    def test_getVersion(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_INSTANCE)
        result = registry.getVersion("flymine")
        self.assertEqual(
            result,
            {
                "API Version:": "30",
                "Release Version:": "48 2019 October",
                "InterMine Version:": "4.1.0",
            },
        )
        mock_get.assert_called_once_with(REGISTRY_URL + "/flymine")

    @patch("intermine.registry.requests.get")
    def test_getVersion_missing_mine(self, mock_get):
        mock_get.return_value = _mock_response({})
        self.assertEqual(
            registry.getVersion("flymin"),
            "No such mine available",
        )
        mock_get.assert_called_once_with(REGISTRY_URL + "/flymin")

    @patch("intermine.registry.requests.get")
    def test_getInfo(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_INSTANCE)
        buf = io.StringIO()
        with redirect_stdout(buf):
            result = registry.getInfo("flymine")
        self.assertIsNone(result)
        expected = "\n".join([
            "Description: An integrated database for Drosophila genomics",
            "URL: https://www.flymine.org/flymine",
            "API Version: 30",
            "Release Version: 48 2019 October",
            "InterMine Version: 4.1.0",
            "Organisms: ",
            "D. melanogaster",
            "Neighbours: ",
            "MODs",
        ]) + "\n"
        self.assertEqual(buf.getvalue(), expected)
        mock_get.assert_called_once_with(REGISTRY_URL + "/flymine")

    @patch("intermine.registry.requests.get")
    def test_getInfo_missing_mine(self, mock_get):
        mock_get.return_value = _mock_response({})
        self.assertEqual(
            registry.getInfo("flymin"),
            "No such mine available",
        )
        mock_get.assert_called_once_with(REGISTRY_URL + "/flymin")

    @patch("intermine.registry.Service")
    @patch("intermine.registry.requests.get")
    def test_getData(self, mock_get, mock_service):
        mock_get.return_value = _mock_response(SAMPLE_INSTANCE)
        mock_query = MagicMock()
        mock_query.rows.return_value = [
            {"name": "Zebra dataset"},
            {"url": "https://example.org/missing-name"},
            {"name": "Alpha dataset"},
        ]
        mock_service.return_value.new_query.return_value = mock_query

        buf = io.StringIO()
        with redirect_stdout(buf):
            result = registry.getData("flymine")

        self.assertIsNone(result)
        self.assertEqual(
            buf.getvalue(),
            "No info available\n"
            "Name: Alpha dataset\n"
            "Name: Zebra dataset\n",
        )
        mock_get.assert_called_once_with(REGISTRY_URL + "/flymine")
        mock_service.assert_called_once_with("https://www.flymine.org/flymine")
        mock_service.return_value.new_query.assert_called_once_with("DataSet")
        mock_query.add_view.assert_called_once_with("name", "url")
        mock_query.rows.assert_called_once_with()

    @patch("intermine.registry.Service")
    @patch("intermine.registry.requests.get")
    def test_getData_missing_mine(self, mock_get, mock_service):
        mock_get.return_value = _mock_response({})
        self.assertEqual(
            registry.getData("flymin"),
            "No such mine available",
        )
        mock_get.assert_called_once_with(REGISTRY_URL + "/flymin")
        mock_service.assert_not_called()

    @patch("intermine.registry.requests.get")
    def test_getMines_all(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_INSTANCES)
        buf = io.StringIO()
        with redirect_stdout(buf):
            result = registry.getMines()
        self.assertIsNone(result)
        self.assertEqual(buf.getvalue(), "FlyMine\nXenMine\nYeastMine\n")
        mock_get.assert_called_once_with(REGISTRY_URL)

    @patch("intermine.registry.requests.get")
    def test_getMines_by_organism(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_INSTANCES)
        buf = io.StringIO()
        with redirect_stdout(buf):
            result = registry.getMines("D. melanogaster")
        self.assertIsNone(result)
        self.assertEqual(buf.getvalue(), "FlyMine\nXenMine\n")
        mock_get.assert_called_once_with(REGISTRY_URL)

    @patch("intermine.registry.requests.get")
    def test_getMines_missing_organism(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_INSTANCES)
        buf = io.StringIO()
        with redirect_stdout(buf):
            result = registry.getMines("D. melanogaste")
        self.assertEqual(result, "No such mine available")
        self.assertEqual(buf.getvalue(), "")
        mock_get.assert_called_once_with(REGISTRY_URL)


if __name__ == "__main__":
    unittest.main()
