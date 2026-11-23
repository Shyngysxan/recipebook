"""python manage.py test apps.accounts   (10–12 апта: тіркелу, JWT, қорғалған API, рөлдер мен рұқсаттар)"""
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.recipes.models import Recipe, Review

User = get_user_model()
BASE = "/api/drf"
GOOD = {"username": "newbie", "email": "newbie@example.com", "password": "Strong#Pass2026"}
RECIPE = {"title": "Тест рецепт", "ingredients": "тұз", "instructions": "араластыру", "cooking_time": 10}


class RegistrationTests(APITestCase):
    def setUp(self):
        User.objects.create_user("existing", "existing@example.com", "Existing#Pass1")

    def test_register_hashes_password(self):
        resp = self.client.post(f"{BASE}/auth/register/", GOOD, format="json")
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertNotIn("password", resp.data)
        user = User.objects.get(username="newbie")
        self.assertNotEqual(user.password, GOOD["password"])
        self.assertTrue(user.check_password(GOOD["password"]))

    def test_duplicate_and_invalid_data(self):
        dup = self.client.post(f"{BASE}/auth/register/", dict(GOOD, username="EXISTING"), format="json")
        self.assertEqual(dup.status_code, 400)
        bad_email = self.client.post(f"{BASE}/auth/register/", dict(GOOD, email="nope"), format="json")
        self.assertEqual(bad_email.status_code, 400)
        short = self.client.post(f"{BASE}/auth/register/", dict(GOOD, password="123"), format="json")
        self.assertEqual(short.status_code, 400)


class JwtTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("jwtuser", "jwt@example.com", "Jwt#Pass2026")

    def login(self):
        resp = self.client.post(f"{BASE}/auth/token/", {"username": "jwtuser", "password": "Jwt#Pass2026"}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        return resp.data

    def auth(self, access):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + access)

    # ---- токен алу және жаңарту ----
    def test_token_obtain_and_refresh(self):
        tokens = self.login()
        self.assertIn("access", tokens)
        self.assertIn("refresh", tokens)
        refreshed = self.client.post(f"{BASE}/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.data)

    def test_wrong_credentials_and_bad_refresh(self):
        bad = self.client.post(f"{BASE}/auth/token/", {"username": "jwtuser", "password": "wrong"}, format="json")
        self.assertEqual(bad.status_code, 401)
        bad_refresh = self.client.post(f"{BASE}/auth/token/refresh/", {"refresh": "invalid.token"}, format="json")
        self.assertEqual(bad_refresh.status_code, 401)

    # ---- қорғалған маршруттар ----
    def test_me_requires_valid_token(self):
        self.assertEqual(self.client.get(f"{BASE}/auth/me/").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid.token.value")
        self.assertEqual(self.client.get(f"{BASE}/auth/me/").status_code, 401)
        self.auth(self.login()["access"])
        resp = self.client.get(f"{BASE}/auth/me/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["username"], "jwtuser")

    def test_anonymous_can_read_but_not_write(self):
        self.assertEqual(self.client.get(f"{BASE}/recipes/").status_code, 200)
        self.assertEqual(self.client.post(f"{BASE}/recipes/", RECIPE, format="json").status_code, 401)
        self.assertEqual(self.client.post(f"{BASE}/categories/", {"name": "Сусындар"}, format="json").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid.token.value")
        self.assertEqual(self.client.post(f"{BASE}/recipes/", RECIPE, format="json").status_code, 401)

    def test_authenticated_write_sets_owner(self):
        self.auth(self.login()["access"])
        other = User.objects.create_user("other", "other@example.com", "Other#Pass2026")
        created = self.client.post(f"{BASE}/recipes/", dict(RECIPE, author=other.id), format="json")
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(Recipe.objects.get(pk=created.data["id"]).author, self.user)   # author клиенттен емес, токеннен
        url = f"{BASE}/recipes/{created.data['id']}/"
        self.assertEqual(self.client.patch(url, {"title": "Жаңа атау"}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.client.credentials()
        self.assertEqual(self.client.delete(url).status_code, 401)


# ======================= 12-апта: рөлдер мен рұқсаттар =======================
class RolesAndPermissionsTests(APITestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)     # топтар + admin_demo, editor_demo, user_demo, user2_demo

    def login(self, username, password):
        self.client.credentials()
        resp = self.client.post(f"{BASE}/auth/token/", {"username": username, "password": password}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + resp.data["access"])
        return resp.data

    def as_user(self):    self.login("user_demo", "User12345!")
    def as_user2(self):   self.login("user2_demo", "User212345!")
    def as_editor(self):  self.login("editor_demo", "Editor12345!")
    def as_admin(self):   self.login("admin_demo", "Admin12345!")

    def test_roles_in_profile_token_and_registration(self):
        # жаңа тіркелген қолданушы User тобына түседі
        self.client.post(f"{BASE}/auth/register/", GOOD, format="json")
        self.assertEqual(list(User.objects.get(username="newbie").groups.values_list("name", flat=True)), ["User"])
        # профильде де, токен ішінде де рөл бар
        self.as_editor()
        self.assertEqual(self.client.get(f"{BASE}/auth/me/").data["roles"], ["Editor"])
        tokens = self.login("admin_demo", "Admin12345!")
        from rest_framework_simplejwt.tokens import AccessToken
        payload = AccessToken(tokens["access"])
        self.assertEqual(payload["roles"], ["Admin"])
        self.assertEqual(payload["username"], "admin_demo")

    def test_owner_and_editor_rules_for_recipes(self):
        self.as_user()
        created = self.client.post(f"{BASE}/recipes/", RECIPE, format="json")
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.data["author"], self.client.get(f"{BASE}/auth/me/").data["id"])
        url = f"{BASE}/recipes/{created.data['id']}/"

        self.as_user2()                                              # бөтен адам -> 403
        self.assertEqual(self.client.patch(url, {"title": "Чужой"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)

        self.as_user()                                               # иесі -> 200
        self.assertEqual(self.client.patch(url, {"title": "Өзімдікі"}, format="json").status_code, 200)

        self.as_editor()                                             # Editor кез келгенін өзгертеді
        self.assertEqual(self.client.patch(url, {"title": "Editor"}, format="json").status_code, 200)

        self.as_user()
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_only_admin_manages_categories(self):
        payload = {"name": "Сусындар"}
        self.assertEqual(self.client.post(f"{BASE}/categories/", payload, format="json").status_code, 401)
        self.as_user()
        self.assertEqual(self.client.post(f"{BASE}/categories/", payload, format="json").status_code, 403)
        self.as_editor()
        self.assertEqual(self.client.post(f"{BASE}/categories/", payload, format="json").status_code, 403)
        self.as_admin()
        created = self.client.post(f"{BASE}/categories/", payload, format="json")
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(self.client.delete(f"{BASE}/categories/{created.data['id']}/").status_code, 204)

    def test_review_permissions(self):
        recipe = Recipe.objects.create(**RECIPE)
        payload = {"recipe": recipe.id, "author_name": "Тест", "rating": 5}
        self.assertEqual(self.client.post(f"{BASE}/reviews/", payload, format="json").status_code, 401)
        self.as_user()
        created = self.client.post(f"{BASE}/reviews/", payload, format="json")
        self.assertEqual(created.status_code, 201, created.content)
        url = f"{BASE}/reviews/{created.data['id']}/"
        self.assertEqual(self.client.patch(url, {"rating": 4}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.as_editor()
        self.assertEqual(self.client.patch(url, {"rating": 4}, format="json").status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(Review.objects.filter(pk=created.data["id"]).exists())
