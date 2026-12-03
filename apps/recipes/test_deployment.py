from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse
from PIL import Image


class DeploymentTests(TestCase):
    def test_readiness_reports_database_availability(self):
        path = reverse("health")
        self.assertEqual(self.client.get(path).json(), {"status": "ok"})
        with patch("apps.recipes.deploy_views.connection.cursor", side_effect=OperationalError):
            response = self.client.get(path)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})

    def test_production_media_serves_only_recipe_images(self):
        with TemporaryDirectory() as directory, self.settings(DEBUG=False, MEDIA_ROOT=directory):
            recipes = Path(directory) / "recipes"
            recipes.mkdir()
            image = BytesIO()
            Image.new("RGB", (2, 2)).save(image, format="PNG")
            (recipes / "photo.png").write_bytes(image.getvalue())
            (recipes / "document.svg").write_text("<svg></svg>", encoding="utf-8")
            (Path(directory) / "outside.png").write_bytes(image.getvalue())
            path = reverse("recipe-image", args=["photo.png"])
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["Content-Type"], "image/png")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(b"".join(response.streaming_content), image.getvalue())
            self.assertEqual(self.client.get("/media/recipes/document.svg").status_code, 404)
            self.assertEqual(self.client.get("/media/recipes/../outside.png").status_code, 404)
