"""
Жаңа сайт қабатының маршруттары (namespace = "site").
Негізгі urls.py ішінде ескі сайт маршруттарынан ЖОҒАРЫ қосылады:
    path("", include("apps.recipes.site_urls")),
Қайтару: сол бір жолды комментарийге алу жеткілікті.
"""
from django.urls import path
from . import site_views as v

app_name = "site"

urlpatterns = [
    path("", v.home, name="home"),
    path("favorites/", v.favorites_redirect, name="favorites"),
    path("recipes/<int:pk>/", v.recipe_page, name="recipe"),
    path("recipes/<int:pk>/review/", v.add_review, name="review"),
    path("ajax/recipes/", v.recipes_json, name="recipes_json"),
    path("ajax/suggest/", v.suggest_json, name="suggest_json"),
    path("ajax/favorite/<int:pk>/", v.toggle_favorite, name="favorite"),
    path("login/", v.SiteLoginView.as_view(), name="login"),
    path("logout/", v.logout_view, name="logout"),
    path("register/", v.register_view, name="register"),
]
