"""HTTPS discovery and HTTP requests for registry-backed helpers."""

from urllib.parse import quote, urlsplit

import requests

REGISTRY_URL = "https://registry.intermine.org/service/instances"
REQUEST_TIMEOUT = 30


def request(method, url, *, token=None, **kwargs):
    """Reject redirects and keep credentials out of URLs and error messages."""
    headers = {"Authorization": "Token " + token} if token else {}
    try:
        response = requests.request(
            method,
            url,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
            **kwargs,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise type(error)("InterMine request failed") from None
    if 300 <= response.status_code < 400:
        raise requests.HTTPError("InterMine request refused a redirect")
    return response


def get_instance(mine):
    """Return the registry record for one mine."""
    url = REGISTRY_URL + "/" + quote(mine, safe="")
    return request("GET", url).json().get("instance")


def instance_url(instance):
    """Validate a registry URL before using it as a service destination."""
    if instance is None:
        raise ValueError("No such mine available")
    if not isinstance(instance, dict):
        raise TypeError("The registry returned an invalid instance record")
    url = instance["url"]
    if not isinstance(url, str) or any(
        char.isspace() or ord(char) < 32 or ord(char) == 127 for char in url
    ):
        raise ValueError("The registry must provide a valid HTTPS instance URL")
    if any(char in url for char in ("\\", "?", "#")):
        raise ValueError("The registry must provide a valid HTTPS instance URL")
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        raise ValueError(
            "The registry must provide a valid HTTPS instance URL"
        ) from None
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or port == 0
    ):
        raise ValueError("The registry must provide a valid HTTPS instance URL")
    return url.rstrip("/")


def get_saved_queries(url, token):
    """Read saved queries and validate the account response."""
    response = request("GET", url + "/service/user/queries", token=token)
    queries = response.json()["queries"]
    if not isinstance(queries, dict):
        raise TypeError("The service returned an invalid saved-query response")
    return queries
