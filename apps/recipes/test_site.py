"""
Жаңа сайт қабатының тесттері.   python manage.py test apps.recipes.test_site
(site_urls.py негізгі urls.py ішіне қосылған болуы керек, Favorite моделінің миграциясы жасалған болуы керек.)
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, Cuisine, Favorite, Recipe, Review

User = get_user_model()


class SiteTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("aigerim", "aigerim@example.com", "Pass#12345678")
        self.category = Category.objects.create(name="Ыстық тағамдар", icon="🍖")
        self.cuisine = Cuisine.objects.create(name="Қазақ асханасы")
        self.plov = self.make_recipe("Плов", cooking_time=120, ingredients="1 кг күріш\n1 кг сәбіз")

    def make_recipe(self, title, **extra):
        data = dict(title=title, ingredients="тұз", instructions="Күрішті жуып, 15 минут қуырыңыз.",
                    cooking_time=30, category=self.category, cuisine=self.cuisine)
        data.update(extra)
        return Recipe.objects.create(**data)

    def ajax(self, **params):
        resp = self.client.get(reverse("site:recipes_json"), params)
        self.assertEqual(resp.status_code, 200)
        return resp.json()

    # ---------- беттер ----------
    def test_home_renders_recipes(self):
        resp = self.client.get(reverse("site:home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Дәмді рецепттер каталогы")
        self.assertContains(resp, "Плов")

    def test_recipe_page_and_404(self):
        resp = self.client.get(reverse("site:recipe", args=[self.plov.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "1 кг күріш")
        self.assertContains(resp, "15 минут")
        self.assertEqual(self.client.get(reverse("site:recipe", args=[99999])).status_code, 404)

    # ---------- тірі іздеу, сүзгі, пагинация ----------
    def test_pagination_and_infinite_scroll_data(self):
        for i in range(11):
            self.make_recipe(f"Рецепт {i}")
        first = self.ajax()
        self.assertEqual(first["count"], 12)
        self.assertTrue(first["has_next"])
        second = self.ajax(page=2)
        self.assertFalse(second["has_next"])
        self.assertEqual(second["page"], 2)

    def test_search_ignores_case_and_filters(self):
        self.make_recipe("Тирамису", difficulty="hard")
        self.assertEqual(self.ajax(q="плов")["count"], 1)
        self.assertEqual(self.ajax(q="ПЛОВ")["count"], 1)
        self.assertEqual(self.ajax(difficulty="hard")["count"], 1)
        self.assertEqual(self.ajax(category=self.category.id)["count"], 2)
        self.assertEqual(self.ajax(q="жоқсөз")["count"], 0)

    def test_sorting_fastest_first(self):
        self.make_recipe("Жылдам тағам", cooking_time=5)
        html = self.ajax(sort="fast")["html"]
        self.assertLess(html.index("Жылдам тағам"), html.index("Плов"))

    def test_suggest(self):
        data = self.client.get(reverse("site:suggest_json"), {"q": "пл"}).json()
        self.assertEqual([r["id"] for r in data["results"]], [self.plov.id])
        self.assertEqual(self.client.get(reverse("site:suggest_json"), {"q": ""}).json()["results"], [])

    # ---------- таңдаулылар ----------
    def test_favorite_requires_login(self):
        resp = self.client.post(reverse("site:favorite", args=[self.plov.id]))
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()["error"], "auth")

    def test_favorite_toggle_and_filter(self):
        self.client.force_login(self.user)
        url = reverse("site:favorite", args=[self.plov.id])
        self.assertTrue(self.client.post(url).json()["favorited"])
        self.assertEqual(self.ajax(fav=1)["count"], 1)
        self.assertFalse(self.client.post(url).json()["favorited"])
        self.assertEqual(Favorite.objects.count(), 0)
        self.client.logout()
        self.assertEqual(self.ajax(fav=1)["count"], 0)            # аноним үшін бос

    # ---------- пікірлер ----------
    def test_review_requires_login(self):
        resp = self.client.post(reverse("site:review", args=[self.plov.id]), {"rating": 5})
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("site:login"), resp["Location"])
        self.assertEqual(Review.objects.count(), 0)

    def test_review_create_update_and_invalid(self):
        self.client.force_login(self.user)
        url = reverse("site:review", args=[self.plov.id])
        self.client.post(url, {"rating": 5, "comment": "Өте дәмді"})
        self.assertEqual(Review.objects.get().rating, 5)
        self.client.post(url, {"rating": 3, "comment": "Жаңарттым"})
        self.assertEqual(Review.objects.count(), 1)                 # жаңа емес, жаңартылды
        self.assertEqual(Review.objects.get().rating, 3)
        self.client.post(url, {"rating": 9})
        self.assertEqual(Review.objects.get().rating, 3)            # қате баға қабылданбайды

    # ---------- кіру / тіркелу / шығу ----------
    def test_register_login_logout(self):
        reg = self.client.post(reverse("site:register"), {
            "username": "newbie", "email": "newbie@example.com",
            "password1": "Strong#Pass2026", "password2": "Strong#Pass2026"})
        self.assertEqual(reg.status_code, 302)
        user = User.objects.get(username="newbie")
        self.assertTrue(user.groups.filter(name="User").exists())
        self.assertEqual(self.client.post(reverse("site:logout")).status_code, 302)
        self.assertEqual(self.client.get(reverse("site:logout")).status_code, 405)    # тек POST
        login = self.client.post(reverse("site:login"), {"username": "newbie", "password": "Strong#Pass2026"})
        self.assertEqual(login.status_code, 302)

    def test_register_rejects_mismatch_and_duplicate_email(self):
        bad = self.client.post(reverse("site:register"), {
            "username": "x1", "email": "x1@example.com", "password1": "Strong#Pass2026", "password2": "Other#Pass2026"})
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(User.objects.filter(username="x1").exists())
        dup = self.client.post(reverse("site:register"), {
            "username": "x2", "email": "AIGERIM@example.com", "password1": "Strong#Pass2026", "password2": "Strong#Pass2026"})
        self.assertEqual(dup.status_code, 200)
        self.assertFalse(User.objects.filter(username="x2").exists())
