"""
Сайттың жаңа беттері мен AJAX-тері (дизайн жаңартуы).
API (/api/drf/...) мен ескі беттерге тиіспейді.
"""
import operator
from functools import reduce

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.models import Group
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .forms import LoginForm, RegisterForm
from .models import Category, Cuisine, Favorite, Recipe, Review

PAGE_SIZE = 9
USER_GROUP = "User"

SORTS = [
    ("new", "Жаңалары алдымен", ("-created_at", "-id")),
    ("old", "Ескілері алдымен", ("created_at", "id")),
    ("fast", "Жылдам дайындалатындар", ("cooking_time", "id")),
    ("rating", "Рейтингі жоғарылар", ("-avg_rating", "-id")),
    ("az", "Әліпби бойынша (А–Я)", ("title", "id")),
]
SORT_ORDER = {key: order for key, _label, order in SORTS}
DIFFICULTIES = [("easy", "Жеңіл"), ("medium", "Орташа"), ("hard", "Қиын")]


# ---------------------------------------------------------------- көмекші функциялар
def _positive_int(value, default=None):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return number if number > 0 else default


def search_q(text, fields):
    """
    Регистрге қарамайтын іздеу. SQLite кириллицада icontains регистрді ажыратады,
    сондықтан әр сөздің бірнеше жазылуы (түпнұсқа, кіші, бас, бірінші әріп бас) тексеріледі.
    Бірнеше сөз болса – барлығы табылуы керек.
    """
    conditions = []
    for term in text.split():
        variants = {term, term.lower(), term.upper(), term.capitalize()}
        q = Q()
        for field in fields:
            for variant in variants:
                q |= Q(**{f"{field}__icontains": variant})
        conditions.append(q)
    return reduce(operator.and_, conditions) if conditions else Q()


RECIPE_SEARCH_FIELDS = ["title", "description", "ingredients", "category__name", "cuisine__name"]


def selected_params(params):
    sort = params.get("sort") if params.get("sort") in SORT_ORDER else "new"
    difficulty = params.get("difficulty") if params.get("difficulty") in dict(DIFFICULTIES) else ""
    return {
        "q": (params.get("q") or "").strip(),
        "category": _positive_int(params.get("category"), ""),
        "cuisine": _positive_int(params.get("cuisine"), ""),
        "difficulty": difficulty,
        "sort": sort,
        "fav": "1" if params.get("fav") == "1" else "",
    }


def build_queryset(sel, user, annotate=True):
    qs = Recipe.objects.select_related("category", "cuisine")
    if sel["q"]:
        qs = qs.filter(search_q(sel["q"], RECIPE_SEARCH_FIELDS))
    if sel["category"]:
        qs = qs.filter(category_id=sel["category"])
    if sel["cuisine"]:
        qs = qs.filter(cuisine_id=sel["cuisine"])
    if sel["difficulty"]:
        qs = qs.filter(difficulty=sel["difficulty"])
    if sel["fav"]:
        qs = qs.filter(favorited_by__user=user) if user.is_authenticated else qs.none()
    if not annotate:
        return qs                      # санау үшін: JOIN/GROUP BY қажет емес
    # тізімде ұзын мәтін өрістері (ингредиент, дайындау жолы) керек емес – жүктемейміз
    qs = qs.defer("ingredients", "instructions")
    qs = qs.annotate(avg_rating=Avg("reviews__rating"), reviews_total=Count("reviews", distinct=True))
    return qs.order_by(*SORT_ORDER[sel["sort"]])


def paginate(qs, page):
    start = (page - 1) * PAGE_SIZE
    items = list(qs[start:start + PAGE_SIZE + 1])
    return items[:PAGE_SIZE], len(items) > PAGE_SIZE


def decorate(recipes, user):
    """Карточкаға қажетті қосымша мәндер: белгіше, түс, таңдаулы белгісі."""
    fav_ids = set()
    if user.is_authenticated and recipes:
        fav_ids = set(Favorite.objects.filter(user=user, recipe__in=recipes).values_list("recipe_id", flat=True))
    for recipe in recipes:
        recipe.icon = recipe.category.icon if recipe.category_id and recipe.category.icon else "🍽️"
        recipe.tint = (recipe.category_id or 0) % 6
        recipe.is_fav = recipe.id in fav_ids
    return recipes


def render_cards(request, recipes, sel, page):
    return render_to_string("site/_cards.html", {
        "recipes": recipes, "sel": sel, "first_page": page == 1,
        "need_login": bool(sel["fav"]) and not request.user.is_authenticated,
    }, request=request)


# ---------------------------------------------------------------- беттер
def home(request):
    sel = selected_params(request.GET)
    page = _positive_int(request.GET.get("page"), 1)
    qs = build_queryset(sel, request.user)
    items, has_next = paginate(qs, page)
    recipes = decorate(items, request.user)
    return render(request, "site/home.html", {
        "recipes": recipes, "sel": sel, "page": page, "has_next": has_next,
        "total": build_queryset(sel, request.user, annotate=False).count(),
        "first_page": page == 1,
        "need_login": bool(sel["fav"]) and not request.user.is_authenticated,
        "categories": Category.objects.annotate(n=Count("recipes")).order_by("name"),
        "cuisines": Cuisine.objects.order_by("name"),
        "sorts": [(key, label) for key, label, _ in SORTS],
        "difficulties": DIFFICULTIES,
    })


@require_GET
def recipes_json(request):
    sel = selected_params(request.GET)
    page = _positive_int(request.GET.get("page"), 1)
    qs = build_queryset(sel, request.user)
    items, has_next = paginate(qs, page)
    recipes = decorate(items, request.user)
    return JsonResponse({
        "html": render_cards(request, recipes, sel, page),
        # жалпы санды тек 1-бетте есептейміз (шексіз айналдыруда қайта керек емес)
        "count": build_queryset(sel, request.user, annotate=False).count() if page == 1 else None,
        "has_next": has_next, "page": page,
    })


@require_GET
def suggest_json(request):
    text = (request.GET.get("q") or "").strip()
    if not text:
        return JsonResponse({"results": []})
    found = Recipe.objects.filter(search_q(text, ["title"])).select_related("category")[:6]
    return JsonResponse({"results": [
        {"id": r.id, "title": r.title, "url": reverse("site:recipe", args=[r.id]),
         "icon": r.category.icon if r.category_id and r.category.icon else "🍽️"}
        for r in found
    ]})


def recipe_page(request, pk):
    recipe = get_object_or_404(
        Recipe.objects.select_related("category", "cuisine", "author")
        .annotate(avg_rating=Avg("reviews__rating"), reviews_total=Count("reviews", distinct=True)), pk=pk)
    decorate([recipe], request.user)
    reviews = list(recipe.reviews.order_by("-created_at", "-id"))
    my_review = next((r for r in reviews if request.user.is_authenticated and r.author_name == request.user.get_username()), None)
    similar = decorate(list(
        Recipe.objects.select_related("category").filter(category_id=recipe.category_id).exclude(pk=recipe.pk)[:3]
    ) if recipe.category_id else [], request.user)
    return render(request, "site/recipe.html", {
        "recipe": recipe,
        "ingredients": [line.strip() for line in recipe.ingredients.splitlines() if line.strip()],
        "steps": [line.strip() for line in recipe.instructions.splitlines() if line.strip()],
        "reviews": reviews, "my_review": my_review, "similar": similar,
        "star_values": [5, 4, 3, 2, 1],
    })


@require_POST
def add_review(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    if not request.user.is_authenticated:
        return redirect(f"{reverse('site:login')}?next={reverse('site:recipe', args=[pk])}")
    rating = _positive_int(request.POST.get("rating"))
    comment = (request.POST.get("comment") or "").strip()
    if rating is None or not 1 <= rating <= 5:
        messages.error(request, "Бағаны 1-ден 5-ке дейін таңдаңыз.")
    elif len(comment) > 1000:
        messages.error(request, "Пікір 1000 таңбадан аспауы керек.")
    else:
        review, created = Review.objects.update_or_create(
            recipe=recipe, author_name=request.user.get_username(),
            defaults={"rating": rating, "comment": comment})
        messages.success(request, "Пікіріңіз қосылды. Рақмет!" if created else "Пікіріңіз жаңартылды.")
    return redirect(f"{reverse('site:recipe', args=[pk])}#reviews")


@require_POST
def toggle_favorite(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "auth", "login_url": reverse("site:login")}, status=401)
    recipe = get_object_or_404(Recipe, pk=pk)
    favorite, created = Favorite.objects.get_or_create(user=request.user, recipe=recipe)
    if not created:
        favorite.delete()
    return JsonResponse({"favorited": created, "count": Favorite.objects.filter(recipe=recipe).count()})


def favorites_redirect(request):
    """/favorites/ -> каталог, тек таңдаулылар сүзгісімен."""
    return redirect(f"{reverse('site:home')}?fav=1")


# ---------------------------------------------------------------- кіру / шығу / тіркелу
class SiteLoginView(auth_views.LoginView):
    template_name = "site/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        return reverse("site:home")


@require_POST
def logout_view(request):
    auth_logout(request)
    messages.success(request, "Сіз жүйеден шықтыңыз.")
    return redirect("site:home")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("site:home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        group, _ = Group.objects.get_or_create(name=USER_GROUP)
        user.groups.add(group)
        auth_login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, f"Қош келдіңіз, {user.get_username()}!")
        return redirect("site:home")
    return render(request, "site/register.html", {"form": form})
