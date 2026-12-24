from django.test import SimpleTestCase

from Bathynomus.utils.api.get_destination import get_destination_from_url, get_objects_from_url


class GetDestinationTests(SimpleTestCase):
    def test_destination(self):
        self.assertEqual(get_destination_from_url("/api/v1/product/"), "product")
        self.assertIsNone(get_destination_from_url("/api/v1/"))

    def test_objects(self):
        for url, expected in (
            ("/api/v1/", ([], None)),
            ("/api/v1/product/", ([], "product")),
            ("/api/v1/unknown/1/", ([], None)),
            ("/api/v1/product/1", ([("product", "1")], None)),
            ("/api/v1/product/1/audit/", ([("product", "1")], None)),
            ("/api/v1/product/1/test_run/", ([("product", "1")], "test_run")),
            ("/api/v1/product/1/test_run/2/", ([("product", "1"), ("test_run", "2")], None)),
        ):
            with self.subTest(url=url):
                self.assertEqual(get_objects_from_url(url), expected)
