import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import URLError

from intermine.util import openAnything


class InputSources(unittest.TestCase):
    def test_url_error_is_not_reinterpreted_as_xml(self):
        with (
            patch("intermine.util.urlopen", side_effect=URLError("unavailable")),
            self.assertRaises(URLError),
        ):
            openAnything("https://example.test/model")

    def test_existing_file_is_read(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "model.xml"
            source.write_text("<model/>")
            with openAnything(str(source)) as result:
                self.assertEqual(result.read(), "<model/>")

    def test_xml_is_read_as_text(self):
        with openAnything("<model/>") as result:
            self.assertIsInstance(result, StringIO)
            self.assertEqual(result.read(), "<model/>")
