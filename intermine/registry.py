"""Display information from the InterMine registry."""

from intermine import _registry
from intermine.webservice import Service


def getVersion(mine):
    """Return API, release, and InterMine version numbers for a mine."""
    instance = _registry.get_instance(mine)
    if instance is None:
        return "No such mine available"
    return {
        "API Version:": instance["api_version"],
        "Release Version:": instance["release_version"],
        "InterMine Version:": instance["intermine_version"],
    }


def getInfo(mine):
    """Print a mine's description, versions, organisms, and neighbours."""
    instance = _registry.get_instance(mine)
    if instance is None:
        return "No such mine available"
    for label, field in [
        ("Description", "description"),
        ("URL", "url"),
        ("API Version", "api_version"),
        ("Release Version", "release_version"),
        ("InterMine Version", "intermine_version"),
    ]:
        print(label + ": " + str(instance[field]))
    print("Organisms: ")
    for organism in instance["organisms"]:
        print(organism)
    print("Neighbours: ")
    for neighbour in instance["neighbours"]:
        print(neighbour)
    return None


def getData(mine):
    """Print dataset names in alphabetical order for a mine."""
    instance = _registry.get_instance(mine)
    if instance is None:
        return "No such mine available"
    service = Service(_registry.instance_url(instance))
    query = service.new_query("DataSet")
    query.add_view("name", "url")
    names = [row["name"] for row in query.rows()]
    for name in sorted(names):
        print("Name: " + name)
    return None


def getMines(organism=None):
    """Print all mines, optionally filtered by organism."""
    instances = _registry.request("GET", _registry.REGISTRY_URL).json()["instances"]
    found = False
    for instance in instances:
        if organism is None or any(
            candidate.strip() == organism for candidate in instance["organisms"]
        ):
            print(instance["name"])
            found = True
    return None if found else "No such mine available"
