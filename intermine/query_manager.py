"""Read and manage saved queries in an InterMine account."""

from urllib.parse import quote

from lxml import etree

from intermine import _registry

mine = None
token = None
_url = None


def save_mine_and_token(m, t):
    """Validate and remember a mine and API token for saved-query operations.

    Discovery and authentication errors are raised without including the token.
    """
    url = _registry.instance_url(_registry.get_instance(m))
    _registry.get_saved_queries(url, t)
    global mine, token, _url
    mine, token, _url = m, t, url


def _account_url():
    if _url is None:
        raise ValueError("Call save_mine_and_token before accessing saved queries")
    return _url


def get_all_query_names():
    """Return the saved query names, separated by commas."""
    queries = _registry.get_saved_queries(_account_url(), token)
    return ", ".join(queries) if queries else "No saved queries"


def get_query(name):
    """Return the saved query XML for a name."""
    response = _registry.request(
        "GET",
        _account_url() + "/service/user/queries",
        token=token,
        params={"filter": name, "format": "xml"},
    )
    if response.text == "<saved-queries></saved-queries>":
        return "No such query available"
    return response.text


def delete_query(name):
    """Delete a saved query if it exists."""
    if name in ("", ".", ".."):
        raise ValueError("A saved query name must identify a single query")
    url = _account_url()
    if name not in _registry.get_saved_queries(url, token):
        return "No such query available"
    _registry.request(
        "DELETE", url + "/service/user/queries/" + quote(name, safe=""), token=token
    )
    return name + " is deleted"


def post_query(value):
    """Save query XML, prompting before replacing an existing query name."""
    root = etree.fromstring(value)
    name = root.attrib["name"]
    url = _account_url()
    version = int(_registry.request("GET", url + "/service/version/ws").text)
    parameter = "query" if version >= 27 else "xml"
    queries = _registry.get_saved_queries(url, token)
    if name in queries:
        print("The query name exists")
        if input("Do you want to replace the old query? [y/n]") != "y":
            print("Use a query name other than " + name)
            return None
    _registry.request(
        "PUT", url + "/service/user/queries", token=token, params={parameter: value}
    )
    if name not in _registry.get_saved_queries(url, token):
        print("Note: the service did not return the posted query name")
        return "Incorrect format"
    return name + " is posted"
