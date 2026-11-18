import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from intermine.errors import WebserviceError
from intermine.lists.listmanager import ListManager
from intermine.model import Model
from intermine.query import Query


class ListInputs(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.service.root = "https://example.test/service"
        self.service.LIST_PATH = "/lists"
        self.service.LIST_CREATION_PATH = "/lists"
        self.service.QUERY_LIST_UPLOAD_PATH = "/query/tolist"
        self.service.QUERY_LIST_APPEND_PATH = "/query/append/tolist"
        self.service.LIST_APPENDING_PATH = "/lists/append"
        self.service.prefetch_depth = 1
        self.service.prefetch_id_only = False
        fixture = Path(__file__).parent / "testservice/service"
        self.service.opener.read.return_value = (fixture / "lists").read_text()
        self.upload = json.dumps(
            {
                "wasSuccessful": True,
                "listName": "test-list-1",
                "unmatchedIdentifiers": [],
            }
        ).encode()
        self.service.opener.post_plain_text.return_value = self.upload
        self.manager = ListManager(self.service)
        self.model = Model(str(fixture / "model"))

    def test_file_handle_is_uploaded(self):
        result = self.manager.create_list(
            io.StringIO("Alice\nBob"), "Employee", name="test-list-1"
        )
        self.assertEqual(result.name, "test-list-1")
        self.assertEqual(
            self.service.opener.post_plain_text.call_args.args[1], "Alice\nBob"
        )

    def test_path_filename_can_be_created_and_appended(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "identifiers.txt"
            path.write_text("Alice\nBob")
            target = self.manager.create_list(path, "Employee", name="test-list-1")
            target.append(path)
        self.assertEqual(self.service.opener.post_plain_text.call_count, 2)
        for call in self.service.opener.post_plain_text.call_args_list:
            self.assertEqual(call.args[1], "Alice\nBob")

    def test_identifier_generator_is_uploaded(self):
        result = self.manager.create_list(
            (name for name in ["Alice", "Bob"]), "Employee", name="test-list-1"
        )
        self.assertEqual(result.name, "test-list-1")
        self.assertEqual(
            self.service.opener.post_plain_text.call_args.args[1], '"Alice"\n"Bob"'
        )

    def test_empty_inputs_raise_before_upload(self):
        for content in ([], iter([]), io.StringIO(""), "   "):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.manager.create_list(content, "Employee", name="test-list-1")
        self.service.opener.post_plain_text.assert_not_called()

    def test_query_upload_does_not_count_results(self):
        self.service.get_results.side_effect = AssertionError(
            "Unexpected count request"
        )
        self.service.opener.open.return_value = io.BytesIO(self.upload)
        query = Query(self.model, self.service, root="Employee").select("name")
        result = self.manager.create_list(query, name="test-list-1")
        self.assertEqual(result.name, "test-list-1")
        self.assertEqual(
            self.service.opener.open.call_args.args[0],
            "https://example.test/service/query/tolist",
        )

    def test_append_identifiers_does_not_attempt_a_list_union(self):
        target = self.manager.get_list("test-list-1")
        target.append(["Alice", "Bob"])
        self.service.opener.open.assert_not_called()
        self.assertEqual(
            self.service.opener.post_plain_text.call_args.args[1], '"Alice"\n"Bob"'
        )

    def test_append_query_does_not_fetch_results(self):
        self.service.get_results.side_effect = AssertionError(
            "Unexpected results request"
        )
        self.service.opener.open.return_value = io.BytesIO(self.upload)
        query = Query(self.model, self.service, root="Employee").select("name")
        target = self.manager.get_list("test-list-1")
        self.assertIs(target.append(query), target)
        self.assertEqual(
            self.service.opener.open.call_args.args[0],
            "https://example.test/service/query/append/tolist",
        )

    def test_append_list_union_failure_is_not_retried_as_identifiers(self):
        target = self.manager.get_list("test-list-1")
        self.service.opener.open.side_effect = WebserviceError("union unavailable")
        with self.assertRaisesRegex(WebserviceError, "union unavailable"):
            target.append([target, self.manager.get_list("test-list-2")])
        self.service.opener.post_plain_text.assert_not_called()

    def test_append_saved_list_names_uses_union(self):
        self.service.new_query.side_effect = lambda root: Query(
            self.model, self.service, root=root
        )
        self.service.opener.open.side_effect = lambda *args: io.BytesIO(self.upload)
        target = self.manager.get_list("test-list-1")
        target.append(["test-list-1", "test-list-2"])
        self.assertEqual(self.service.opener.open.call_count, 2)
        self.assertIn(
            "/lists/union/json?", self.service.opener.open.call_args_list[0].args[0]
        )
        self.assertEqual(
            self.service.opener.open.call_args_list[1].args[0],
            "https://example.test/service/query/append/tolist",
        )
        self.service.opener.post_plain_text.assert_not_called()

    def test_append_mixed_list_objects_and_names_uses_union(self):
        self.service.new_query.side_effect = lambda root: Query(
            self.model, self.service, root=root
        )
        self.service.opener.open.side_effect = lambda *args: io.BytesIO(self.upload)
        target = self.manager.get_list("test-list-1")
        target.append([target, "test-list-2"])
        self.assertEqual(self.service.opener.open.call_count, 2)
        self.assertIn(
            "lists=test-list-1%3Btest-list-2",
            self.service.opener.open.call_args_list[0].args[0],
        )
        self.service.opener.post_plain_text.assert_not_called()
