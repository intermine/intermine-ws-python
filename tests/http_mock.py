import json
import unittest
from collections import deque
from unittest.mock import patch

import requests


class HTTPTestCase(unittest.TestCase):
    """Keep request preparation real and replace only network I/O."""

    def setUp(self):
        self.sent = []
        self.options = []
        self.responses = deque()
        send = patch("requests.adapters.HTTPAdapter.send", side_effect=self.respond)
        send.start()
        self.addCleanup(send.stop)

    def queue_json(self, value, status=200):
        self.queue_text(json.dumps(value), status, {"Content-Type": "application/json"})

    def queue_text(self, value, status=200, headers=None):
        response = requests.Response()
        response.status_code = status
        response._content = value.encode("utf-8")
        response.headers.update(headers or {})
        self.responses.append(response)

    def respond(self, request, **options):
        self.sent.append(request)
        self.options.append(options)
        if not self.responses:
            self.fail("Unexpected HTTP request: " + request.method)
        response = self.responses.popleft()
        if isinstance(response, Exception):
            raise response
        response.request = request
        response.url = request.url
        return response
