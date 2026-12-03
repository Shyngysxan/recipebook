from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.recipes import deploy_views, views
from apps.recipes.forms import LoginForm

urlpatterns = [
    path("healthz/", deploy_views.health, name="health"),
    path("", include("apps.recipes.site_urls")),
    path("", views.home, name="home"),
    path("recipes/<int:pk>/", views.recipe_page),

    # Авторизация
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="recipes/login.html",
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
            next_page="home",  # кіргеннен кейін басты бетке (settings-те LOGIN_REDIRECT_URL керек емес)
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(next_page="home"), name="logout"),
    path("register/", views.register, name="register"),

    path("admin/", admin.site.urls),
    path("api/recipes/", views.recipe_list),
    path("api/recipes/<int:pk>/", views.recipe_detail),
    path("api/drf/auth/", include("apps.accounts.urls")),
    path("api/drf/", include("apps.recipes.api_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        path("media/recipes/<path:name>", deploy_views.recipe_image, name="recipe-image"),
    ]
