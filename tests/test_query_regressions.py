import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from intermine.model import Model
from intermine.query import Query, Template


class QueryRegressionTests(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).parent / "testservice/service/model"
        self.model = Model(str(fixture))
        self.query = Query(self.model, root="Employee")
        self.query.add_view("name")

    def test_keyword_filter_extends_expression_logic(self):
        query = self.query.where(self.model.Employee.age > 10).where(name="Alice")

        xml = ET.fromstring(query.to_xml())
        self.assertEqual(xml.attrib["constraintLogic"], "A and B")
        self.assertEqual(query.get_constraint("B").value, "Alice")
        query.validate_logic()

    def test_explicit_code_is_not_overwritten_by_chained_filters(self):
        self.query.add_constraint("name", "=", "Alice", code="B")
        query = self.query.where(age=10).where(fullTime=True)
        self.assertEqual(query.get_constraint("B").value, "Alice")
        self.assertEqual(len(query.constraints), 3)
        self.assertEqual(
            {c.path for c in query.constraints},
            {"Employee.name", "Employee.age", "Employee.fullTime"},
        )

    def test_explicit_a_after_other_codes_is_preserved(self):
        self.query.add_constraint("age", ">", 10, code="B")
        self.query.add_constraint("name", "=", "Alice", code="A")
        query = self.query.where(fullTime=True)
        self.assertEqual(query.get_constraint("A").value, "Alice")
        self.assertEqual(query.get_constraint("B").value, 10)
        self.assertEqual(len(query.constraints), 3)

    def test_keyword_filter_preserves_existing_or_group(self):
        employee = self.model.Employee
        query = self.query.where((employee.age > 10) | (employee.age < 5))
        filtered = query.where(name="Alice", fullTime=True)

        self.assertEqual(str(filtered.get_logic()), "(A or B) and C and D")
        self.assertEqual(str(query.get_logic()), "A or B")
        filtered.validate_logic()

    def test_expression_filter_preserves_existing_or_group(self):
        employee = self.model.Employee
        query = self.query.where((employee.age > 10) | (employee.age < 5))
        filtered = query.where(employee.name == "Alice")

        self.assertEqual(str(filtered.get_logic()), "(A or B) and C")
        filtered.validate_logic()

    def test_expression_and_keywords_share_logic(self):
        query = self.query.where(self.model.Employee.age > 10, name="Alice")

        self.assertEqual(str(query.get_logic()), "A and B")
        query.validate_logic()

    def test_expression_branches_have_independent_constraint_codes(self):
        employee = self.model.Employee
        first = self.query.where(employee.age > 10)
        second = self.query.where(employee.age > 20)

        self.assertEqual(first.get_constraint("A").value, 10)
        self.assertEqual(second.get_constraint("A").value, 20)
        self.assertEqual(self.query.constraints, [])

    def test_more_than_alphabet_size_independent_keyword_branches(self):
        branches = [self.query.where(age=age) for age in range(30)]

        for age, branch in enumerate(branches):
            with self.subTest(age=age):
                self.assertEqual([c.code for c in branch.constraints], ["A"])
                self.assertEqual(branch.get_constraint("A").value, age)
        self.assertEqual(self.query.constraints, [])

    def test_branches_of_constrained_query_reuse_next_code(self):
        query = self.query.where(self.model.Employee.age > 10)
        first = query.where(name="Alice")
        second = query.where(name="Bob")

        self.assertEqual(first.get_constraint("B").value, "Alice")
        self.assertEqual(second.get_constraint("B").value, "Bob")
        self.assertEqual([c.code for c in query.constraints], ["A"])

    def test_positional_filter_extends_explicit_logic(self):
        query = self.query.where(self.model.Employee.age > 10)
        filtered = query.where("name", "=", "Alice", code="Z")

        self.assertEqual(str(filtered.get_logic()), "A and Z")
        self.assertEqual(filtered.get_constraint("Z").value, "Alice")
        filtered.validate_logic()

    def test_tuple_filter_extends_explicit_logic(self):
        query = self.query.where(self.model.Employee.age > 10)
        filtered = query.where(("name", "=", "Alice"))

        self.assertEqual(str(filtered.get_logic()), "A and B")
        filtered.validate_logic()

    def test_filters_without_expression_keep_automatic_and_logic(self):
        filters = [
            ((), {"age": 10}),
            (("age", "=", 10), {}),
            ((("age", "=", 10),), {}),
        ]
        for args, kwargs in filters:
            with self.subTest(args=args, kwargs=kwargs):
                query = self.query.where(*args, **kwargs)
                query.add_constraint("name", "=", "Alice")

                self.assertEqual(str(query.get_logic()), "A and B")

    def test_last_available_constraint_code_can_be_used_by_expression(self):
        for age in range(25):
            self.query.add_constraint("age", "!=", age)

        filtered = self.query.where(self.model.Employee.age > 25)

        self.assertEqual(filtered.get_constraint("Z").value, 25)
        self.assertEqual(len(filtered.constraints), 26)
        filtered.validate_logic()

    def test_expression_uses_actual_codes_after_explicit_constraint(self):
        self.query.add_constraint("name", "=", "Alice", code="Z")
        filtered = self.query.where(self.model.Employee.age > 10)

        self.assertEqual(str(filtered.get_logic()), "Z and A")
        self.assertEqual(filtered.get_constraint("Z").value, "Alice")
        self.assertEqual(filtered.get_constraint("A").value, 10)
        filtered.validate_logic()

    def test_clone_preserves_prefetch_configuration(self):
        self.query.prefetch_depth = 4
        self.query.prefetch_id_only = True
        self.query.name = "Employees"
        self.query.description = "Employee names"

        cloned = self.query.clone()

        self.assertEqual(cloned.prefetch_depth, 4)
        self.assertTrue(cloned.prefetch_id_only)
        self.assertEqual(cloned.name, "Employees")
        self.assertEqual(cloned.description, "Employee names")

    def test_invalid_constraint_preserves_constructor_error_context(self):
        with self.assertRaises(TypeError) as caught:
            self.query.add_constraint("age", "INVALID", 10)

        self.assertIsInstance(caught.exception.__cause__, TypeError)

    def test_template_clone_preserves_display_metadata(self):
        template = Template(self.model, root="Employee")
        template.title = "Employee names"
        template.user_name = "alice"
        template.view_types = ["Employee"]

        cloned = template.clone()
        cloned.view_types.append("Department")

        self.assertEqual(cloned.title, "Employee names")
        self.assertEqual(cloned.user_name, "alice")
        self.assertEqual(template.view_types, ["Employee"])
        self.assertEqual(cloned.view_types, ["Employee", "Department"])

    def test_disabled_template_constraint_is_omitted_and_parameters_renumbered(self):
        template = Template(self.model, root="Employee")
        template.name = "Employees"
        template.add_constraint("age", ">", 10, optional="off")
        template.add_constraint("name", "=", "Alice")

        self.assertEqual(
            template.to_query_params(),
            {
                "name": "Employees",
                "userName": "",
                "constraint1": "Employee.name",
                "op1": "=",
                "value1": "Alice",
                "code1": "B",
            },
        )


if __name__ == "__main__":
    unittest.main()
