#!/usr/bin/env python3
"""
The test and clean code is shamelessly stolen from
http://da44en.wordpress.com/2002/11/22/using-distutils/
"""

import logging
import os
import sys
import time
from ast import literal_eval
from glob import glob
from os.path import basename, splitext
from os.path import join as pjoin
from pathlib import Path
from typing import ClassVar
from unittest import TestLoader, TextTestRunner

from setuptools import Command, setup

VERSION = literal_eval(
    (Path(__file__).parent / "intermine" / "__init__.py")
    .read_text()
    .partition("=")[2]
    .strip()
)

log = logging.getLogger(__name__)

OPTIONS = {
    "name": "intermine",
    "packages": ["intermine", "intermine.lists"],
    "provides": ["intermine"],
    "version": VERSION,
    "description": "InterMine WebService client",
    "author": "InterMine team",
    "author_email": "all@intermine.org",
    "url": "https://intermine.org",
    "install_requires": [
        "requests>=2.33.0",
        "pandas>=2.2.3",
        "lxml>=6.1.0",
        "certifi>=2026.10.18",
        "idna>=3.15",
        "urllib3>=2.8.0",
    ],
    "extras_require": {"plots": ["matplotlib>=3.9.2"]},
    "keywords": ["webservice", "genomic", "bioinformatics"],
    "classifiers": [
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        (
            "License :: OSI Approved :: GNU Library or "
            "Lesser General Public License (LGPL)"
        ),
        "License :: OSI Approved :: BSD License",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Scientific/Engineering :: Bio-Informatics",
        "Topic :: Scientific/Engineering :: Information Analysis",
        "Operating System :: OS Independent",
    ],
    "python_requires": ">=3.10",
    "license": "LGPL, BSD",
    "long_description": """\
InterMine Webservice Client
----------------------------

A Python API to access bioinformatics
 data warehouses powered by the InterMine platform.

""",
}


class TestCommand(Command):
    description = "Run unit tests"
    user_options: ClassVar = [
        ("verbose", "v", "produce verbose output"),
        ("testmodule=", "t", "test module name"),
    ]
    boolean_options: ClassVar = ["verbose"]

    def initialize_options(self):
        self._dir = os.getcwd()
        self.test_prefix = "test_"
        self.verbose = 0
        self.testmodule = None

    def finalize_options(self):
        pass

    def run(self):
        """
        Finds all the tests modules in tests/, and runs them,
         exiting after they are all done
        """
        from tests.server import TestServer
        from tests.test_core import WebserviceTest

        log.setLevel(logging.DEBUG if self.verbose else logging.WARNING)
        if self.verbose >= 2:
            self.announce(f"Setting log level to DEBUG ({logging.DEBUG})", level=2)
            logging.basicConfig(level=logging.DEBUG)

        testfiles = []
        if self.testmodule is None:
            for t in glob(pjoin(self._dir, "tests", self.test_prefix + "*.py")):
                if not t.endswith("__init__.py"):
                    testfiles.append(".".join(["tests", splitext(basename(t))[0]]))
        else:
            testfiles.append(self.testmodule)

        server = TestServer(daemonise=True, silent=(self.verbose < 3))
        server.start()
        WebserviceTest.TEST_PORT = server.port

        self.announce(
            "Waiting for test server to start on port " + str(server.port), level=2
        )
        time.sleep(1)

        self.announce("Test files:" + str(testfiles), level=2)
        tests = TestLoader().loadTestsFromNames(testfiles)
        t = TextTestRunner(verbosity=self.verbose)
        result = t.run(tests)
        failed, errored = map(len, (result.failures, result.errors))
        sys.exit(failed + errored)


class PrintVersion(Command):
    user_options: ClassVar = []

    def initialize_options(self):
        self.version = None

    def finalize_options(self):
        self.version = OPTIONS["version"]

    def run(self):
        print(self.version)


class LiveTestCommand(TestCommand):
    def initialize_options(self):
        TestCommand.initialize_options(self)
        self.test_prefix = "live"


class CleanCommand(Command):
    """
    Remove all build files and all compiled files
    =============================================

    Remove everything from build, including that
    directory, and all .pyc files
    """

    user_options: ClassVar = [("verbose", "v", "produce verbose output")]

    def initialize_options(self):
        self._files_to_delete = []
        self._dirs_to_delete = []

        for root, dirs, files in os.walk("."):
            for f in files:
                if f.endswith(".pyc"):
                    self._files_to_delete.append(pjoin(root, f))
        for root, dirs, files in os.walk(pjoin("build")):
            for f in files:
                self._files_to_delete.append(pjoin(root, f))
            for d in dirs:
                self._dirs_to_delete.append(pjoin(root, d))
        # reverse dir list to only get empty dirs
        self._dirs_to_delete.reverse()
        self._dirs_to_delete.append("build")

        self.verbose = 0

    def finalize_options(self):
        pass

    def run(self):
        for clean_me in self._files_to_delete:
            if self.dry_run:
                log.info("Would have unlinked " + clean_me)
            else:
                try:
                    self.announce("Deleting " + clean_me, level=2)
                    os.unlink(clean_me)
                except OSError:
                    message = f"Failed to delete file {clean_me}"
                    log.warning(message)
        for clean_me in self._dirs_to_delete:
            if self.dry_run:
                log.info("Would have rmdir'ed " + clean_me)
            else:
                if os.path.exists(clean_me):
                    try:
                        self.announce("Going to remove " + clean_me, level=2)
                        os.rmdir(clean_me)
                    except OSError:
                        message = f"Failed to delete dir {clean_me}"
                        log.warning(message)
                elif clean_me != "build":
                    log.warning(clean_me + " does not exist")


extra = {
    "cmdclass": {
        "clean": CleanCommand,
        "test": TestCommand,
        "livetest": LiveTestCommand,
        "version": PrintVersion,
    }
}

OPTIONS.update(extra)

setup(**OPTIONS)
