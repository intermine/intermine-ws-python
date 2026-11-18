from io import StringIO
from os import PathLike
from os.path import isfile
from urllib.request import urlopen


def openAnything(source):
    if isinstance(source, str) and source.lower().startswith(
        ("http:", "https:", "ftp:", "file:")
    ):
        return urlopen(source)
    if isinstance(source, PathLike) or isinstance(source, str) and isfile(source):
        return open(source)
    return StringIO(str(source))


class ReadableException(Exception):
    def __init__(self, message, cause=None):
        self.message = message
        self.cause = cause

    def __str__(self):
        if self.cause is None:
            return repr(self.message)
        else:
            return repr(self.message) + repr(self.cause)
