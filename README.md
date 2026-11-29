# Recipebook — сайт рецептов (Django + Django REST Framework)

Веб-приложение «Recipebook» — каталог рецептов казахской и мировой кухни: ингредиенты и способ приготовления,
поиск по названию, фильтры по категории и кухне, отзывы с оценками, регистрация и вход.
Проект выполняется по неделям курса Backend; в репозитории накапливается весь пройденный материал.

## Возможности

- каталог рецептов с поиском, фильтром по категориям и национальным кухням, сортировкой;
- карточка рецепта: ингредиенты, шаги приготовления, время, порции, сложность;
- отзывы и оценки рецептов (1–5), средняя оценка;
- регистрация, вход и выход пользователей;
- админ-панель Django;
- REST API на Django REST Framework (сериализаторы, CRUD для рецептов, категорий, кухонь и отзывов,
  выборки по связанным сущностям, проверка данных и корректные коды ошибок);
- фильтрация, текстовый поиск, сортировка и пагинация списка рецептов в API (по 5 записей на страницу);
- регистрация пользователей через API, JWT-аутентификация (access/refresh), профиль текущего пользователя;
- роли (Admin, Editor, User), права доступа на уровне роли и владельца записи (ответы 401 и 403);
- правила валидации данных, единый JSON-формат ошибок 400 и автоматизированные тесты API (22 теста);
- хранение данных в PostgreSQL, настройки (`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, доступ к БД) задаются переменными окружения, секреты не попадают в Git;
- фото рецептов загружаются через админ-панель, сама админ-панель оформлена в едином стиле с сайтом (светлая и тёмная темы).

## Технологии

Python 3.12, Django, Django REST Framework, django-filter, djangorestframework-simplejwt, PostgreSQL (драйвер psycopg 3), python-dotenv, Pillow, HTML/CSS/JS (шаблоны Django), Postman.

## Структура проекта

```
recipebook/
├── recipebook/            # настройки проекта (settings.py, urls.py, wsgi.py, asgi.py)
├── apps/
│   ├── accounts/          # регистрация, JWT, роли (недели 10–12)
│   │   ├── management/commands/setup_roles.py
│   │   ├── roles.py  serializers.py  views.py  urls.py  tests.py
│   └── recipes/           # приложение (можно перенести в другой проект целиком)
│       ├── migrations/
│       ├── fixtures/      # тестовые данные
│       ├── templates/
│       ├── management/commands/seed_reviews.py
│       ├── management/commands/seed_demo_recipes.py
│       ├── admin.py  apps.py  forms.py  models.py  views.py  tests.py
│       ├── serializers.py     # сериализаторы DRF (недели 7–8)
│       ├── api_views.py       # представления DRF (недели 7–8)
│       ├── api_urls.py        # маршруты API (недели 7–8)
│       ├── permissions.py     # права доступа по ролям и владельцу (неделя 12)
│       ├── exceptions.py      # единый формат ошибок валидации (неделя 13)
│       ├── tests.py           # автотесты API (неделя 13)
│       ├── test_config.py     # проверки конфигурации, PostgreSQL, .gitignore, админки (неделя 14)
│       ├── templates/admin/base_site.html + static/recipebook_admin/admin.css   # оформление админ-панели
│       ├── filters.py         # фильтр, поиск, сортировка (неделя 9)
│       └── pagination.py      # пагинация (неделя 9)
├── docs/
│   ├── ER_diagram.md
│   └── Recipebook_API.postman_collection.json
├── .env.example           # шаблон переменных окружения (без секретов)
├── .gitignore             # .env, media/, .venv/, базы данных и т. д.
├── manage.py
├── requirements.txt
└── README.md
```

## Запуск проекта

Требования: Python 3.12 и PostgreSQL 14+ (установщик: https://www.postgresql.org/download/).

```bash
# 1. клонировать репозиторий и перейти в папку проекта
git clone <ССЫЛКА_НА_РЕПОЗИТОРИЙ>
cd recipebook

# 2. виртуальное окружение
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

# 3. зависимости
pip install -r requirements.txt     # django, DRF, simplejwt, django-filter, psycopg, python-dotenv, Pillow
```

```bash
# 4. база данных PostgreSQL (один раз): выполнить в psql под пользователем postgres
#    psql -U postgres
CREATE USER recipebook_user WITH PASSWORD 'ваш_пароль';
CREATE DATABASE recipebook OWNER recipebook_user ENCODING 'UTF8';
ALTER USER recipebook_user CREATEDB;      -- нужно только для запуска автотестов
\q
```

```bash
# 5. переменные окружения: скопировать шаблон и заполнить
copy .env.example .env              # Windows   (cp .env.example .env — macOS / Linux)
# в .env указать SECRET_KEY, DB_PASSWORD и остальные значения (файл .env в Git не попадает)
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"   # новый SECRET_KEY

# 6. миграции, роли и тестовые данные
python manage.py migrate
python manage.py setup_roles
python manage.py seed_demo_recipes                                # демо-рецепты (или loaddata <файл из fixtures>)
python manage.py createsuperuser                                  # для входа в /admin/

# 7. проверка и запуск
python manage.py check
python manage.py dbinfo                                           # покажет vendor: postgresql и настройки (без секретов)
python manage.py runserver
```

Сайт: http://127.0.0.1:8000/ · Админка: http://127.0.0.1:8000/admin/ ·
API (Browsable API): http://127.0.0.1:8000/api/drf/recipes/

Роли и демонстрационные пользователи (нужны для проверки прав):
```bash
python manage.py setup_roles
```

Необязательно:
- `python manage.py seed_demo_recipes` добавляет 14 демо-рецептов, чтобы в базе было не менее 20 записей
  (`--clear` удаляет только их);
- `python manage.py seed_reviews` добавляет демо-отзывы к имеющимся рецептам (`--clear` удаляет только их).

## Модели и связи

| Модель | Поля | Связи |
|---|---|---|
| `Category` | name, icon | 1 категория → много рецептов |
| `Cuisine` | name | 1 кухня → много рецептов |
| `Recipe` | title, description, ingredients, instructions, image (фото, необязательно), cooking_time, servings, difficulty, created_at | `category` → Category, `cuisine` → Cuisine, `author` → User (все `SET_NULL`) |
| `Review` | author_name, rating (1–5), comment, created_at | `recipe` → Recipe (`CASCADE`, `related_name="reviews"`) |

ER-диаграмма: [docs/ER_diagram.md](docs/ER_diagram.md)

```mermaid
erDiagram
    USER ||--o{ RECIPE : "author"
    CATEGORY ||--o{ RECIPE : "category"
    CUISINE ||--o{ RECIPE : "cuisine"
    RECIPE ||--o{ REVIEW : "reviews"
```

## REST API (префикс `/api/drf/`)

| Метод | URL | Назначение |
|---|---|---|
| GET, POST | `/api/drf/recipes/` | список рецептов (с фильтрами, поиском, сортировкой и пагинацией) / создание (нужен JWT) |
| GET, PUT, PATCH, DELETE | `/api/drf/recipes/<id>/` | один рецепт (GET — вместе с отзывами) |
| GET | `/api/drf/recipes/<id>/reviews/` | отзывы рецепта |
| GET, POST | `/api/drf/categories/` | список категорий / создание |
| GET, PUT, PATCH, DELETE | `/api/drf/categories/<id>/` | одна категория |
| GET | `/api/drf/categories/<id>/recipes/` | рецепты категории |
| GET, POST | `/api/drf/cuisines/` | список кухонь / создание |
| GET, PUT, PATCH, DELETE | `/api/drf/cuisines/<id>/` | одна кухня |
| GET | `/api/drf/cuisines/<id>/recipes/` | рецепты кухни |
| GET, POST | `/api/drf/reviews/` | отзывы / создание отзыва |
| GET, PUT, PATCH, DELETE | `/api/drf/reviews/<id>/` | один отзыв |

Операции записи (POST, PUT, PATCH, DELETE) защищены: нужен заголовок `Authorization: Bearer <access>`; подробности – в разделе «Аутентификация и роли».

Ранее реализованные ручные JSON-маршруты (`/api/recipes/`, `/api/recipes/<id>/`) сохранены.

В ответе рецепта связанные данные выводятся рядом с идентификаторами: `category_detail`, `cuisine_detail`,
`category_name`, `cuisine_name`, `average_rating`, `reviews_count`. При записи передаются только id
(`"category": 2`, `"cuisine": 1`).

### Пример: создание рецепта

```http
POST /api/drf/recipes/
Content-Type: application/json

{
  "title": "Плов",
  "description": "Сытный рассыпчатый плов.",
  "ingredients": "1 кг риса\n1 кг моркови",
  "instructions": "Промыть рис.\nОбжарить мясо.",
  "cooking_time": 90,
  "servings": 6,
  "difficulty": "medium",
  "category": 2,
  "cuisine": 1
}
```
Ответ: `201 Created` и созданный рецепт.

### Ошибки

| Ситуация | Код | Ответ |
|---|---|---|
| рецепта / категории / кухни с таким id нет | 404 | `{"detail": "No Recipe matches the given query."}` |
| нет обязательного поля | 400 | `{"title": ["This field is required."], ...}` |
| название короче 2 символов | 400 | сообщение `validate_title` |
| несуществующий `category` / `cuisine` / `recipe` | 400 | `Invalid pk "99999" - object does not exist.` |
| оценка вне диапазона 1–5 | 400 | `Ensure this value is less than or equal to 5.` |

При удалении категории или кухни рецепты сохраняются (`SET_NULL`); при удалении рецепта удаляются его отзывы (`CASCADE`).

## Фильтрация, поиск, сортировка и пагинация (неделя 9)

Все параметры применяются к списку рецептов `GET /api/drf/recipes/` и сочетаются друг с другом.
В списке по 5 записей на страницу.

| Параметр | Что делает | Допустимые значения | Пример |
|---|---|---|---|
| `category` | фильтр по категории | id категории | `?category=2` |
| `cuisine` | фильтр по национальной кухне | id кухни | `?cuisine=3` |
| `difficulty` | фильтр по сложности | `easy`, `medium`, `hard` | `?difficulty=easy` |
| `min_time` | время приготовления не меньше, мин | целое число | `?min_time=30` |
| `max_time` | время приготовления не больше, мин | целое число | `?max_time=60` |
| `search` | текстовый поиск | любой текст; несколько слов – все должны встретиться | `?search=плов` |
| `ordering` | сортировка | `created_at`, `cooking_time`, `title`, `servings`; `-` перед именем – по убыванию; несколько полей через запятую | `?ordering=-created_at` |
| `page` | номер страницы | 1, 2, 3, … | `?page=2` |

Поиск идёт по полям: `title`, `description`, `ingredients`, название категории и название кухни.
По умолчанию список отсортирован от новых рецептов к старым (`-created_at`).

Примеры (параметры можно комбинировать):

```
GET /api/drf/recipes/?difficulty=easy
GET /api/drf/recipes/?category=2&difficulty=hard
GET /api/drf/recipes/?max_time=30&ordering=cooking_time
GET /api/drf/recipes/?search=күріш&ordering=-created_at
GET /api/drf/recipes/?difficulty=easy&cuisine=3&search=а&ordering=cooking_time&page=1
GET /api/drf/recipes/?page=2
```

Формат ответа (пагинация):

```json
{
  "count": 23,
  "next": "http://127.0.0.1:8000/api/drf/recipes/?page=2",
  "previous": null,
  "results": [ { "id": 14, "title": "...", "...": "..." } ]
}
```
`count` – сколько записей найдено всего (с учётом фильтров), `results` – не более 5 записей текущей страницы,
`next` и `previous` – ссылки на соседние страницы. Параметры фильтра сохраняются в ссылках.

Ошибки параметров:

| Ситуация | Код | Ответ |
|---|---|---|
| несуществующая страница (`?page=999`) | 404 | `{"detail": "Invalid page."}` |
| недопустимое значение фильтра (`?difficulty=super`, `?category=abc`) | 400 | сообщение об ошибке для поля |
| неизвестное поле в `ordering` | 200 | параметр игнорируется, действует порядок по умолчанию |
| ничего не найдено | 200 | `{"count": 0, "results": []}` |

Особенности реализации:
- Фильтры (`category`, `cuisine`, `difficulty`, `min_time`, `max_time`) – `django-filter`, класс `RecipeFilter`.
- В SQLite поиск по кириллице чувствителен к регистру («плов» не находит «Плов»), поэтому написан
  `MultiCaseSearchFilter`: он проверяет несколько вариантов написания слова (как введено, строчными, прописными,
  с заглавной первой буквой).
- К сортировке добавляется `id` (`StableOrderingFilter`), чтобы при одинаковых значениях записи не перемешивались
  между страницами.
- Пагинация подключена только к списку рецептов; списки категорий, кухонь и отзывов остались без пагинации.

### Настройки (`settings.py`)

```python
INSTALLED_APPS = [
    # ...
    "rest_framework",
    "django_filters",
    "apps.recipes",
]

REST_FRAMEWORK = {
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
}
```

## Аутентификация и роли (недели 10–12)

### Эндпоинты

| Метод | URL | Назначение | Коды |
|---|---|---|---|
| POST | `/api/drf/auth/register/` | регистрация (`username`, `email`, `password`) | 201, 400 |
| POST | `/api/drf/auth/token/` | получить пару токенов `access` + `refresh` | 200, 401 |
| POST | `/api/drf/auth/token/refresh/` | обновить `access` по `refresh` | 200, 401 |
| GET | `/api/drf/auth/me/` | профиль текущего пользователя (нужен JWT) | 200, 401 |

Использование токена:

```http
POST /api/drf/recipes/
Authorization: Bearer <access-токен>
Content-Type: application/json
```

- Пароль хранится только в виде хеша (`create_user`), в ответах пароль не возвращается.
- Проверки регистрации: уникальность `username` (без учёта регистра) и `email`, корректность email, минимальная длина пароля (8 символов) и правила `AUTH_PASSWORD_VALIDATORS`.
- Срок жизни: `access` – 30 минут, `refresh` – 1 день (`SIMPLE_JWT` в `settings.py`). В токен добавлены `username` и `roles`.
- Новый пользователь автоматически получает роль `User`.

### Роли

Роль – это группа Django (`Group`). Группы создаёт команда `python manage.py setup_roles`.

| Роль | Описание |
|---|---|
| Admin | полный доступ (суперпользователь тоже считается Admin) |
| Editor | модератор: изменяет и удаляет любые рецепты и отзывы, справочники не меняет |
| User | создаёт рецепты и отзывы, изменяет и удаляет только свои рецепты (пользователь без группы действует как User) |

Демонстрационные пользователи (создаются `setup_roles`, пароли только для проверки):

| Пользователь | Пароль | Роль |
|---|---|---|
| `admin_demo` | `Admin12345!` | Admin |
| `editor_demo` | `Editor12345!` | Editor |
| `user_demo` | `User12345!` | User |
| `user2_demo` | `User212345!` | User |

### Матрица прав

| Действие | Аноним | User | Editor | Admin |
|---|---|---|---|---|
| Просмотр рецептов, категорий, кухонь, отзывов (GET) | ✅ | ✅ | ✅ | ✅ |
| Создать рецепт (владелец – автор из токена) | 401 | ✅ | ✅ | ✅ |
| Изменить / удалить свой рецепт | 401 | ✅ | ✅ | ✅ |
| Изменить / удалить чужой рецепт | 401 | 403 | ✅ | ✅ |
| Создать отзыв | 401 | ✅ | ✅ | ✅ |
| Изменить / удалить отзыв | 401 | 403 | ✅ | ✅ |
| Создать / изменить / удалить категорию или кухню | 401 | 403 | 403 | ✅ |
| Профиль `/auth/me/` | 401 | ✅ | ✅ | ✅ |

Классы прав – `apps/recipes/permissions.py`:
`IsAdminOrReadOnly` (категории, кухни), `IsOwnerOrEditorOrReadOnly` (рецепты, права на уровне объекта),
`IsEditorOrReadOnly` (изменение и удаление отзывов). Рецепты без владельца (`author = null`) могут изменять только Editor и Admin.

### Коды ответов

| Код | Когда |
|---|---|
| 401 Unauthorized | нет токена, токен недействителен или просрочен |
| 403 Forbidden | пользователь аутентифицирован, но роль или владелец не позволяют действие |
| 400 Bad Request | некорректные данные (повторный username, неверный email, слабый пароль) |

### Сценарии проверки

1. `python manage.py setup_roles`, затем Postman: Import коллекции, запустить всю коллекцию.
   Папка «🔑 Токендер» получает токены четырёх пользователей; папка «🔐 12-апта» проверяет регистрацию,
   401 (без токена и с недействительным токеном), 403 (чужой рецепт, категория, отзыв) и успешные запросы по ролям.
   Остальные папки выполняются с токеном `admin_demo`.
2. Автотесты: `python manage.py test apps.accounts`.

### Настройки (`settings.py`)

```python
from datetime import timedelta

INSTALLED_APPS = [
    # ...
    "rest_framework",
    "rest_framework_simplejwt",
    "django_filters",
    "apps.accounts",
    "apps.recipes",
]

REST_FRAMEWORK = {
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "AUTH_HEADER_TYPES": ("Bearer",),
}
```

В `urls.py` проекта:

```python
path("api/drf/auth/", include("apps.accounts.urls")),
path("api/drf/", include("apps.recipes.api_urls")),
```

## Валидация и автоматизированное тестирование (неделя 13)

### Правила валидации

Проверки находятся в сериализаторах (`apps/recipes/serializers.py`); модели и миграции не менялись.

| № | Объект | Правило | Ошибка |
|---|---|---|---|
| 1 | Рецепт | `title`: не короче 2 символов и не состоит только из цифр | 400, поле `title` |
| 2 | Рецепт | `cooking_time`: от 1 до 1440 минут | 400, поле `cooking_time` |
| 3 | Рецепт | `servings`: от 1 до 50 | 400, поле `servings` |
| 4 | Отзыв | `rating` от 1 до 5; `author_name` не короче 2 символов; `comment` не длиннее 1000 символов | 400, соответствующее поле |
| 5 | Категория, кухня | `name`: не короче 2 символов и уникально без учёта регистра (в том числе для кириллицы) | 400, поле `name` |
| 6 | Связи | `category`, `cuisine`, `recipe` должны существовать; `difficulty` – `easy`, `medium` или `hard` | 400, `Invalid pk` / `not a valid choice` |

Значения `author` задаются сервером и клиентом не принимаются; ошибки допустимых значений фильтров (`?difficulty=super`) также возвращаются в едином формате.

### Единый формат ошибки валидации

Все ответы `400 Bad Request` имеют одинаковую структуру (`apps/recipes/exceptions.py`, настройка `EXCEPTION_HANDLER`):

```json
{
  "error": "validation_error",
  "message": "Деректер дұрыс емес.",
  "errors": {
    "cooking_time": ["Дайындау уақыты 1 минуттан 1440 минутқа дейін болуы керек."],
    "title": ["Рецепт атауы кемінде 2 таңбадан тұруы керек."]
  }
}
```
`errors` – словарь «поле → список сообщений»; ошибки, не относящиеся к полю, выводятся под ключом `non_field_errors`.
Ответы `401`, `403` и `404` сохраняют вид `{"detail": "..."}`. Поэтому примеры ответов `400` в разделах предыдущих недель
(`{"username": [...]}`, `{"title": [...]}`) начиная с этой недели выводятся внутри `errors`.

### Настройка

```python
REST_FRAMEWORK = {
    # ... остальные настройки без изменений ...
    "EXCEPTION_HANDLER": "apps.recipes.exceptions.api_exception_handler",
}
```

### Автотесты

Тесты написаны на `APITestCase` и запускаются командой:

```bash
python manage.py test            # все тесты проекта
python manage.py test apps.recipes
```

| Группа | Что проверяется |
|---|---|
| CRUD (7) | список с пагинацией, карточка со связанными данными, 404, создание с владельцем из токена, изменение (PATCH, PUT), удаление, отзыв и модерация |
| Валидация (8) | обязательные поля, название, время приготовления, порции, недопустимые значения и ссылки, правила отзыва, уникальность названия без учёта регистра, единый формат ошибок |
| Доступ (5) | аноним (401), чужой рецепт (403), Editor, справочники только для Admin, отзывы только для Editor |
| Список (2) | фильтр, поиск без учёта регистра, сортировка, ошибка фильтра в едином формате |

Тесты регистрации и JWT находятся в `apps/accounts/tests.py` (`python manage.py test apps.accounts`).
Postman: папка «13-апта» проверяет те же правила (16 запросов) и единый формат ошибки.

## PostgreSQL и конфигурация приложения (неделя 14)

### Переменные окружения

Все настройки, зависящие от окружения, читаются из переменных окружения; для локальной работы их удобно хранить в файле `.env`
(загружается `python-dotenv`). Шаблон — `.env.example` (без секретов), сам `.env` указан в `.gitignore`.

| Переменная | Назначение | Пример |
|---|---|---|
| `SECRET_KEY` | секретный ключ Django (обязательна, без неё проект не запустится) | сгенерировать командой выше |
| `DEBUG` | режим отладки; по умолчанию выключен | `True` только локально |
| `ALLOWED_HOSTS` | допустимые хосты через запятую | `127.0.0.1,localhost` |
| `CSRF_TRUSTED_ORIGINS` | доверенные HTTPS-источники (для домена в production) | `https://example.com` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | база, пользователь и пароль PostgreSQL | `recipebook`, `recipebook_user`, ... |
| `DB_HOST`, `DB_PORT` | адрес сервера PostgreSQL | `127.0.0.1`, `5432` |

Если обязательная переменная не задана, Django сообщает об этом понятной ошибкой `ImproperlyConfigured`, а не работает с небезопасным значением по умолчанию.

### Перенос данных из SQLite

Если в SQLite уже есть данные, их можно перенести. Пока проект ещё работает с SQLite, выгрузить данные:

```bash
python -X utf8 manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --indent 2 -o data.json
```

Затем переключиться на PostgreSQL (`.env`), выполнить `python manage.py migrate` и загрузить: `python manage.py loaddata data.json`.
Файл `data.json` содержит пользователей с хешами паролей, поэтому в Git его не добавляют.

### Фото рецептов и админ-панель

В модель `Recipe` добавлено необязательное поле `image` (`ImageField`, `upload_to="recipes/%Y/%m/"`). Фото загружаются только
через админ-панель (раздел «Фото» в форме рецепта, есть предпросмотр). На сайте карточка и страница рецепта показывают фото, а если фото нет —
эмодзи категории. Загруженные файлы лежат в `media/` (в Git не попадают); в режиме `DEBUG` их отдаёт Django. Через API поле `image`
доступно только для чтения.

Админ-панель оформлена в стиле сайта (`templates/admin/base_site.html`, `static/recipebook_admin/admin.css`): стеклянные карточки,
фирменные цвета, светлая и тёмная темы. Чтобы шаблон подменил стандартный, `apps.recipes` в `INSTALLED_APPS` стоит выше `django.contrib.admin`.

### Автотесты конфигурации

`python manage.py test apps.recipes.test_config` проверяет: проект работает на PostgreSQL, `.env.example` содержит все ключи без секретов,
`.gitignore` скрывает `.env` и `media/`, в `settings.py` нет захардкоженных секретов, админка использует новое оформление,
превью фото в списке рецептов. Пользователю PostgreSQL для тестов нужно право `CREATEDB`.

## Проверка работы

1. `python manage.py check` — без ошибок.
2. Postman: Import → `docs/Recipebook_API.postman_collection.json`, предварительно выполнить `python manage.py setup_roles`,
   и запустить всю коллекцию (токены, «Сәтті», «Қателер», «9-апта», «12-апта»).
   PUT и DELETE применяются только к рецепту, созданному самой коллекцией, поэтому реальные данные не затрагиваются.
3. Или открыть страницы API в браузере (DRF Browsable API) и проверить формы создания.

## Ход работы по неделям

| Неделя | Что сделано |
|---|---|
| 5 | Выбор темы, структура проекта, модели, каталог рецептов, шаблоны, авторизация |
| 6 | REST API и CRUD на обычных представлениях Django (JsonResponse) |
| 7 | Установка DRF, `ModelSerializer`, generic views, валидация, проверка в Browsable API и Postman |
| 8 | Связанные модели в API: сериализаторы Category, Cuisine, Review, CRUD, выборки по связанным сущностям, вложенный вывод, коллекция Postman, ER-диаграмма |
| 9 | django-filter, фильтрация по category/cuisine/difficulty/времени, текстовый поиск, сортировка, пагинация по 5, не менее 20 записей, документация параметров |
| 10–12 | Регистрация через API, JWT (access/refresh), профиль, роли (группы Django), собственные permission-классы, права по ролям и владельцу, 401/403, коллекция Postman и автотесты, матрица прав |
| 13 | Правила валидации в сериализаторах, единый JSON-формат ошибок 400, 22 автотеста `APITestCase` (CRUD, валидация, доступ, фильтры), папка Postman |
| 14 | PostgreSQL вместо SQLite, драйвер psycopg, `SECRET_KEY`/`DEBUG`/`ALLOWED_HOSTS` и доступ к БД из переменных окружения (`.env`), `.env.example`, `.gitignore`, миграции и тестовые данные в PostgreSQL, команда `dbinfo`, фото рецептов через админ-панель, оформление админ-панели |

## Принятые решения и найденные ошибки

- **Приложение в папке `apps/`.** Приложение перенесено в `apps/recipes`, чтобы переносить его в другой проект целиком.
  В `apps.py` задано `name = "apps.recipes"` и `label = "recipes"`, чтобы не потерять миграции и данные.
  Типичная ошибка после переноса — `ModuleNotFoundError: No module named 'recipes'`: в `INSTALLED_APPS` и
  импортах нужно писать `apps.recipes`.
- **DRF под отдельным префиксом `/api/drf/`.** Так новые маршруты не конфликтуют со старыми JSON-маршрутами и не затрагивают дизайн сайта.
- **Запись — по id, чтение — вложенно.** Клиент передаёт `"category": 2`, а в ответе получает ещё и `category_detail`.
- **Предупреждение `urls.W005` (namespace не уникален).** Возникло из-за двойного `include` одного и того же `api_urls`; оставлено одно подключение.
- **`JSON parse error` в Postman.** Причиной была лишняя запятая и фигурная скобка после скопированного JSON; исправлено вручную.
- **Пагинация меняет формат ответа.** Список рецептов теперь возвращает объект `{count, next, previous, results}`
  вместо массива; тесты Postman-коллекции обновлены под этот формат.
- **Регистр в поиске на SQLite.** Стандартный `icontains` не различает регистр только для латиницы, поэтому для кириллицы
  добавлен собственный фильтр поиска (см. выше).
- **Защита записи и коллекция Postman.** После недели 11 операции записи требуют JWT, поэтому коллекция получает токены
  в первой папке, а прежние запросы выполняются с токеном `admin_demo`.
- **Владелец записи.** В модели `Recipe` уже есть поле `author`; оно сделано «только для чтения» в сериализаторе и
  заполняется из токена при создании, чтобы клиент не мог подменить владельца. Миграции не потребовались.
- **Приложение `accounts` отдельно от `recipes`.** Регистрация, JWT и роли вынесены в `apps/accounts`; маршруты
  `/api/drf/auth/...` не пересекаются со страницами сайта (`/login/`, `/register/`) и ручными маршрутами `/api/recipes/`.
- **Роли как группы Django.** Не потребовалось менять модель пользователя и делать миграции.
- **Валидация в сериализаторах.** Правила находятся рядом с описанием полей API, не требуют миграций и применяются ко всем способам
  записи через API; единый обработчик ошибок даёт клиенту предсказуемый ответ.
- **Уникальность без учёта регистра в Python.** В SQLite `iexact` не различает регистр только у латиницы, поэтому для кириллицы
  названия сравниваются в Python (`lower()`).
- **Тесты через `force_authenticate`.** Роли и права проверяются без получения токенов, а получение JWT проверено отдельно в `apps/accounts/tests.py`.
- **PostgreSQL вместо SQLite.** Данные хранятся в отдельной серверной СУБД, параметры подключения вынесены из кода в переменные окружения. Фильтр поиска из недели 9 оставлен без изменений: в PostgreSQL `icontains` (`ILIKE`) и так не различает регистр кириллицы, лишние варианты регистра ему не мешают, а код работает на обеих СУБД.
- **Значения по умолчанию безопасны.** `DEBUG` по умолчанию выключен, `SECRET_KEY` и пароль БД обязательны: лучше остановить запуск, чем работать с небезопасной настройкой.
- **`.env` и `.env.example`.** Реальные значения лежат только в `.env` (в `.gitignore`), в репозиторий попадает шаблон без секретов; если секрет случайно попал в коммит, его нужно заменить (смена ключа/пароля), а не просто удалить файл.
- **Фото через админ-панель.** Одно необязательное поле `image` и `media/` вне Git; существующие записи не затронуты, без фото показывается эмодзи категории.
