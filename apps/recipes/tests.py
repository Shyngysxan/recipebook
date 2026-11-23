"""
13-апта: API автотесттері (APITestCase).
Іске қосу:  python manage.py test apps.recipes     (немесе барлығы: python manage.py test)

Қамтылғаны:  CRUD (рецепт, пікір) · валидация ережелері және бірыңғай қате форматы · рұқсат ережелері (401 / 403)
             · сүзгі, іздеу, сұрыптау, пагинация.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from apps.accounts.roles import ADMIN, EDITOR, USER

from .models import Category, Cuisine, Recipe, Review

User = get_user_model()
BASE = "/api/drf"


def make_user(username, role):
    user = User.objects.create_user(username, f"{username}@example.com", "Pass#12345678")
    user.groups.add(Group.objects.get_or_create(name=role)[0])
    return user


class ApiTestBase(APITestCase):
    def setUp(self):
        self.owner = make_user("owner", USER)
        self.other = make_user("other", USER)
        self.editor = make_user("editor", EDITOR)
        self.admin = make_user("admin", ADMIN)
        self.category = Category.objects.create(name="Ыстық тағамдар")
        self.cuisine = Cuisine.objects.create(name="Қазақ асханасы")

    def payload(self, **extra):
        data = {
            "title": "Тест рецепт", "description": "Сипаттама", "ingredients": "тұз", "instructions": "араластыру",
            "cooking_time": 30, "servings": 2, "difficulty": "easy",
            "category": self.category.id, "cuisine": self.cuisine.id,
        }
        data.update(extra)
        return data

    def make_recipe(self, **extra):
        data = dict(title="Плов", ingredients="күріш", instructions="пісіру", cooking_time=60,
                    author=self.owner, category=self.category, cuisine=self.cuisine)
        data.update(extra)
        return Recipe.objects.create(**data)

    def assert_uniform_error(self, response, field=None):
        """400 жауабы бірыңғай форматта: error / message / errors."""
        self.assertEqual(response.status_code, 400, response.content)
        self.assertEqual(set(response.data.keys()), {"error", "message", "errors"})
        self.assertEqual(response.data["error"], "validation_error")
        self.assertIsInstance(response.data["errors"], dict)
        if field:
            self.assertIn(field, response.data["errors"])


# ====================== CRUD ======================
class CrudTests(ApiTestBase):
    def test_list_is_public_and_paginated(self):
        for i in range(7):
            self.make_recipe(title=f"Рецепт {i}")
        resp = self.client.get(f"{BASE}/recipes/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["count"], 7)
        self.assertEqual(len(resp.data["results"]), 5)               # бір бетте 5 жазба
        page2 = self.client.get(f"{BASE}/recipes/?page=2")
        self.assertEqual(len(page2.data["results"]), 2)
        self.assertEqual(self.client.get(f"{BASE}/recipes/?page=999").status_code, 404)

    def test_retrieve_returns_related_data(self):
        recipe = self.make_recipe()
        Review.objects.create(recipe=recipe, author_name="Аружан", rating=5)
        resp = self.client.get(f"{BASE}/recipes/{recipe.id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["category_detail"]["name"], "Ыстық тағамдар")
        self.assertEqual(resp.data["cuisine_detail"]["name"], "Қазақ асханасы")
        self.assertEqual(len(resp.data["reviews"]), 1)
        self.assertEqual(resp.data["average_rating"], 5)

    def test_unknown_recipe_returns_404(self):
        self.assertEqual(self.client.get(f"{BASE}/recipes/99999/").status_code, 404)

    def test_create_sets_author_from_token(self):
        self.client.force_authenticate(self.owner)
        resp = self.client.post(f"{BASE}/recipes/", self.payload(author=self.other.id), format="json")
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(Recipe.objects.get(pk=resp.data["id"]).author, self.owner)    # клиенттен емес, токеннен

    def test_owner_can_update_recipe(self):
        recipe = self.make_recipe()
        self.client.force_authenticate(self.owner)
        patched = self.client.patch(f"{BASE}/recipes/{recipe.id}/", {"title": "Жаңа атау"}, format="json")
        self.assertEqual(patched.status_code, 200)
        put = self.client.put(f"{BASE}/recipes/{recipe.id}/", self.payload(title="Толық жаңарту"), format="json")
        self.assertEqual(put.status_code, 200, put.content)
        recipe.refresh_from_db()
        self.assertEqual(recipe.title, "Толық жаңарту")

    def test_owner_can_delete_recipe(self):
        recipe = self.make_recipe()
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete(f"{BASE}/recipes/{recipe.id}/").status_code, 204)
        self.assertFalse(Recipe.objects.filter(pk=recipe.id).exists())

    def test_review_create_and_moderation(self):
        recipe = self.make_recipe()
        self.client.force_authenticate(self.other)
        created = self.client.post(
            f"{BASE}/reviews/", {"recipe": recipe.id, "author_name": "Айгерім", "rating": 4}, format="json")
        self.assertEqual(created.status_code, 201, created.content)
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.client.delete(f"{BASE}/reviews/{created.data['id']}/").status_code, 204)


# ====================== Валидация ======================
class ValidationTests(ApiTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.owner)

    def test_missing_required_fields(self):
        resp = self.client.post(f"{BASE}/recipes/", {}, format="json")
        self.assert_uniform_error(resp, "title")
        for field in ("ingredients", "instructions", "cooking_time"):
            self.assertIn(field, resp.data["errors"])

    def test_title_rules(self):
        self.assert_uniform_error(self.client.post(f"{BASE}/recipes/", self.payload(title="A"), format="json"), "title")
        self.assert_uniform_error(self.client.post(f"{BASE}/recipes/", self.payload(title="12345"), format="json"), "title")

    def test_cooking_time_range(self):
        for bad in (0, 1441):
            resp = self.client.post(f"{BASE}/recipes/", self.payload(cooking_time=bad), format="json")
            self.assert_uniform_error(resp, "cooking_time")
        ok = self.client.post(f"{BASE}/recipes/", self.payload(cooking_time=1440), format="json")
        self.assertEqual(ok.status_code, 201, ok.content)

    def test_servings_range(self):
        for bad in (0, 51):
            resp = self.client.post(f"{BASE}/recipes/", self.payload(servings=bad), format="json")
            self.assert_uniform_error(resp, "servings")

    def test_invalid_difficulty_and_references(self):
        self.assert_uniform_error(
            self.client.post(f"{BASE}/recipes/", self.payload(difficulty="super"), format="json"), "difficulty")
        self.assert_uniform_error(
            self.client.post(f"{BASE}/recipes/", self.payload(category=99999), format="json"), "category")
        self.assert_uniform_error(
            self.client.post(f"{BASE}/recipes/", self.payload(cuisine=99999), format="json"), "cuisine")

    def test_review_rules(self):
        recipe = self.make_recipe()
        base = {"recipe": recipe.id, "author_name": "Айгерім", "rating": 5}
        cases = [
            (dict(base, rating=0), "rating"),
            (dict(base, rating=6), "rating"),
            (dict(base, author_name="A"), "author_name"),
            (dict(base, comment="x" * 1001), "comment"),
            (dict(base, recipe=99999), "recipe"),
        ]
        for data, field in cases:
            self.assert_uniform_error(self.client.post(f"{BASE}/reviews/", data, format="json"), field)
        self.assertEqual(Review.objects.count(), 0)                    # қате деректер сақталмайды

    def test_category_name_is_unique_ignoring_case(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"{BASE}/categories/", {"name": "Сусындар"}, format="json").status_code, 201)
        self.assert_uniform_error(self.client.post(f"{BASE}/categories/", {"name": "сусындар"}, format="json"), "name")
        self.assert_uniform_error(self.client.post(f"{BASE}/categories/", {"name": "A"}, format="json"), "name")

    def test_all_validation_errors_share_one_format(self):
        self.assert_uniform_error(self.client.post(f"{BASE}/recipes/", {}, format="json"))
        self.assert_uniform_error(self.client.post(f"{BASE}/reviews/", {}, format="json"))
        self.client.force_authenticate(None)
        self.assert_uniform_error(self.client.post(f"{BASE}/auth/register/", {}, format="json"), "username")


# ====================== Рұқсаттар ======================
class AccessTests(ApiTestBase):
    def test_anonymous_can_read_but_not_write(self):
        self.assertEqual(self.client.get(f"{BASE}/recipes/").status_code, 200)
        self.assertEqual(self.client.post(f"{BASE}/recipes/", self.payload(), format="json").status_code, 401)

    def test_user_cannot_modify_foreign_recipe(self):
        recipe = self.make_recipe()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(f"{BASE}/recipes/{recipe.id}/", {"title": "Чужой"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(f"{BASE}/recipes/{recipe.id}/").status_code, 403)
        recipe.refresh_from_db()
        self.assertEqual(recipe.title, "Плов")

    def test_editor_can_modify_foreign_recipe(self):
        recipe = self.make_recipe()
        self.client.force_authenticate(self.editor)
        resp = self.client.patch(f"{BASE}/recipes/{recipe.id}/", {"title": "Editor түзетті"}, format="json")
        self.assertEqual(resp.status_code, 200)

    def test_only_admin_manages_categories(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post(f"{BASE}/categories/", {"name": "Сусындар"}, format="json").status_code, 403)
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.client.post(f"{BASE}/categories/", {"name": "Сусындар"}, format="json").status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"{BASE}/categories/", {"name": "Сусындар"}, format="json").status_code, 201)

    def test_user_cannot_edit_review(self):
        review = Review.objects.create(recipe=self.make_recipe(), author_name="Аружан", rating=5)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(f"{BASE}/reviews/{review.id}/", {"rating": 4}, format="json").status_code, 403)
        self.client.force_authenticate(self.editor)
        self.assertEqual(self.client.patch(f"{BASE}/reviews/{review.id}/", {"rating": 4}, format="json").status_code, 200)


# ====================== Сүзгі, іздеу, сұрыптау ======================
class ListQueryTests(ApiTestBase):
    def setUp(self):
        super().setUp()
        self.make_recipe(title="Плов", difficulty="easy", cooking_time=10)
        self.make_recipe(title="Тирамису", difficulty="hard", cooking_time=90)
        self.make_recipe(title="Құймақ", difficulty="easy", cooking_time=50)

    def test_filter_search_and_ordering(self):
        self.assertEqual(self.client.get(f"{BASE}/recipes/?difficulty=easy").data["count"], 2)
        self.assertEqual(self.client.get(f"{BASE}/recipes/?search=плов").data["count"], 1)       # регистрге қарамайды
        ordered = self.client.get(f"{BASE}/recipes/?ordering=cooking_time").data["results"]
        self.assertEqual([r["cooking_time"] for r in ordered], [10, 50, 90])

    def test_invalid_filter_value_is_rejected_in_uniform_format(self):
        resp = self.client.get(f"{BASE}/recipes/?difficulty=super")
        self.assert_uniform_error(resp, "difficulty")
