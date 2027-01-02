from django.test import TestCase
from drf_spectacular.drainage import GENERATOR_STATS, reset_generator_stats
from drf_spectacular.validation import validate_schema
from rest_framework.test import APIClient

from Bathynomus.tests.base import BathynomusData
from Bathynomus.utils.api.schema import get_schema


class SchemaTests(TestCase):
    def test_the_schema_is_valid_and_complete(self):
        reset_generator_stats()
        with GENERATOR_STATS.silence():
            schema = get_schema()
        validate_schema(schema)
        # A warning means drf-spectacular had to guess, e.g. a type
        self.assertFalse(GENERATOR_STATS, "drf-spectacular gave warnings - run the schema view to see them")

        operations = [
            (path, method, operation)
            for path, methods in schema["paths"].items()
            for method, operation in methods.items()
        ]
        self.assertGreater(len(operations), 30)
        for path, method, operation in operations:
            with self.subTest(path=path, method=method):
                self.assertTrue(operation.get("summary"), "Every endpoint needs a summary")
                self.assertTrue(operation["tags"][0][0].isupper(), "Every endpoint is in a named group")
                self.assertIn("403", operation["responses"])
        self.assertNotIn("/api/v1/docs/", schema["paths"])

    def test_ids_in_urls_are_uuids(self):
        parameters = get_schema()["paths"]["/api/v1/product/{product_id}/bug/{id}/"]["get"]["parameters"]
        self.assertEqual(
            {parameter["name"]: parameter["schema"].get("format") for parameter in parameters},
            {"product_id": "uuid", "id": "uuid"},
        )


class SchemaViewTests(BathynomusData, TestCase):
    client_class = APIClient

    def test_only_for_people_who_are_logged_in(self):
        self.assertEqual(self.client.get("/api/v1/schema/").status_code, 401)
        response = self.client.get("/api/v1/docs/")
        self.assertEqual((response.status_code, response["Location"]), (302, "/login/?next=%2Fapi%2Fv1%2Fdocs%2F"))

        self.client.force_login(self.user)
        response = self.client.get("/api/v1/schema/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"title: Bathynomus API", response.content)
        self.assertEqual(self.client.get("/api/v1/schema/?format=json").json()["info"]["title"], "Bathynomus API")

    def test_the_swagger_page_uses_its_own_files(self):
        self.client.force_login(self.user)
        response = self.client.get("/api/v1/docs/")
        self.assertEqual(response.status_code, 200)
        page = response.content.decode()
        self.assertIn("drf_spectacular_sidecar/swagger-ui-dist/swagger-ui-bundle.js", page)
        self.assertNotIn("cdn.jsdelivr.net", page)
        self.assertIn("/api/v1/schema/", page)


class AnswersMatchTheSchemaTests(BathynomusData, TestCase):
    """The services build most answers as dicts. These check that the documentation says what is really in them"""

    client_class = APIClient

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.schema = get_schema()

    def setUp(self):
        super().setUp()
        for permission in ("bug", "requirement", "test_case", "test_run"):
            setattr(self.permission_set, permission, 4)
        self.permission_set.save()
        self.client.force_login(self.user)

    def documented(self, path, method="get", status="200"):
        """The fields the schema says the answer has"""
        content = self.schema["paths"][path][method]["responses"][status]["content"]["application/json"]
        return self.properties(content["schema"])

    def properties(self, schema):
        if "$ref" in schema:
            return self.properties(self.schema["components"]["schemas"][schema["$ref"].split("/")[-1]])
        return schema["properties"]

    def check(self, path, url, method="get", status="200", body=None):
        response = getattr(self.client, method)(url, body, format="json")
        self.assertEqual(str(response.status_code), status, response.content)
        documented = self.documented(path, method, status)
        self.assertEqual(set(response.data), set(documented))

        # The rows of a list too
        if response.data.get("results"):
            row_schema = documented["results"]["items"]
            self.assertEqual(set(response.data["results"][0]), set(self.properties(row_schema)))
        return response.data

    def test_answers(self):
        ours = self.ours
        product, run = ours["product"].pk, ours["test_run"].pk
        for path, url in (
            ("/api/v1/session/", "/api/v1/session/"),
            ("/api/v1/product/", "/api/v1/product/"),
            ("/api/v1/product/{id}/", f"/api/v1/product/{product}/"),
            ("/api/v1/folder/", f"/api/v1/folder/?product={product}"),
            ("/api/v1/test_case/", f"/api/v1/test_case/?product={product}"),
            ("/api/v1/test_case/{id}/", f"/api/v1/test_case/{ours['test_case'].pk}/"),
            (
                "/api/v1/test_case/{test_case_id}/test_case_version/",
                f"/api/v1/test_case/{ours['test_case'].pk}/test_case_version/",
            ),
            ("/api/v1/product/{product_id}/requirement/", f"/api/v1/product/{product}/requirement/"),
            (
                "/api/v1/product/{product_id}/requirement/{id}/",
                f"/api/v1/product/{product}/requirement/{ours['requirement'].pk}/",
            ),
            ("/api/v1/product/{product_id}/test_run/", f"/api/v1/product/{product}/test_run/"),
            ("/api/v1/product/{product_id}/test_run/{id}/", f"/api/v1/product/{product}/test_run/{run}/"),
            (
                "/api/v1/product/{product_id}/test_run/{test_run_id}/test_case_result/{id}/",
                f"/api/v1/product/{product}/test_run/{run}/test_case_result/{ours['test_case_result'].pk}/",
            ),
            ("/api/v1/product/{product_id}/bug/", f"/api/v1/product/{product}/bug/"),
            ("/api/v1/product/{product_id}/bug/{id}/", f"/api/v1/product/{product}/bug/{ours['bug'].pk}/"),
        ):
            with self.subTest(path=path):
                self.check(path, url)

    def test_answers_to_changes(self):
        product = self.ours["product"].pk
        bug = self.check(
            "/api/v1/product/{product_id}/bug/", f"/api/v1/product/{product}/bug/", "post", "201", {
                "title": "new", "steps_to_reproduce": "open", "expected_result": "works", "actual_result": "fails",
                "environment": 0,
            },
        )
        self.check(
            "/api/v1/product/{product_id}/bug/{id}/", f"/api/v1/product/{product}/bug/{bug['id']}/", "patch",
            body={"title": "changed"},
        )
        self.check(
            "/api/v1/product/{product_id}/requirement/", f"/api/v1/product/{product}/requirement/", "post", "201",
            {"title": "new"},
        )
        self.check(
            "/api/v1/product/{product_id}/test_run/", f"/api/v1/product/{product}/test_run/", "post", "201",
            {"title": "new", "test_cases": [str(self.ours["test_case"].pk)]},
        )
