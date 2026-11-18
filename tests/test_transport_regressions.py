import base64
import io
import unittest

from intermine.errors import WebserviceError
from intermine.results import InterMineURLOpener, JSONIterator


class TransportRegressions(unittest.TestCase):
    def test_multiline_footer_preserves_success_status(self):
        response = io.BytesIO(
            b'{"results":[\n["Alice"]\n],\n'
            b'"wasSuccessful":true,\n"statusCode":200,"error":null}\n'
        )
        self.assertEqual(list(JSONIterator(response, lambda row: row)), [["Alice"]])

    def test_multiline_footer_preserves_server_error(self):
        response = io.BytesIO(
            b'{"results":[\n],\n'
            b'"wasSuccessful":false,"statusCode":500,"error":"query failed"}\n'
        )
        with self.assertRaisesRegex(WebserviceError, "query failed"):
            list(JSONIterator(response, lambda row: row))

    def test_long_unicode_credentials_produce_single_line_header(self):
        username, password = "é" * 60, "long password"
        header = InterMineURLOpener((username, password)).headers()["Authorization"]
        self.assertNotIn("\n", header)
        self.assertEqual(
            base64.b64decode(header[6:]).decode(), f"{username}:{password}"
        )

    def test_unauthorized_error_does_not_expose_credentials(self):
        opener = InterMineURLOpener(token="private-token")
        with self.assertRaises(WebserviceError) as error:
            opener.http_error_401(
                "https://example.test", io.BytesIO(b"Denied"), 401, "Unauthorized", {}
            )
        self.assertNotIn("private-token", str(error.exception))

    def test_truncated_response_is_rejected(self):
        response = io.BytesIO(b'{"results":[\n["Alice"]\n')
        with self.assertRaisesRegex(WebserviceError, "Connection interrupted"):
            list(JSONIterator(response, lambda row: row))
