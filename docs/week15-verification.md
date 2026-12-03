# RecipeBook · 15-аптаның тексеру нәтижелері

Қайта орындау командалары мен Windows, Postman және Render қадамдары түбірдегі README файлында көрсетілген.

| Тексеру | Нақты нәтиже |
|---|---|
| `docker compose config --quiet` | Compose v5.8.1 конфигурацияны қабылдады |
| `python manage.py check` | 0 мәселе |
| `python manage.py makemigrations --check --dry-run` | No changes detected |
| `python manage.py test --noinput` | PostgreSQL 16.2 базасында 55 тест өтті |
| Жергілікті Gunicorn, `DEBUG=False` | Каталог, admin login, CSS және `/healthz/` — HTTP 200 |
| Postman коллекциясы, Newman | 19 HTTP сұрау, 20 assertion, 0 сәтсіздік |

## API нәтижелерінен мысалдар

| Әрекет | HTTP |
|---|---:|
| JWT-сіз рецепт қосу | 401 |
| JWT алу және refresh | 200 |
| Автор рецепт жасайды | 201 |
| Автор өз рецептін өзгертеді | 200 |
| Басқа User рецептті өзгертуге тырысады | 403 |
| Editor өзгенің рецептін өңдейді | 200 |
| Автор рецептті өшіреді | 204 |
| Өшірілген рецептті сұрау | 404 |
| Admin санат қосады және өшіреді | 201 және 204 |

Newman сұраулары Gunicorn мен жергілікті PostgreSQL 16.2 арқылы орындалды. Compose PostgreSQL 17 image-ін қолданады. Контейнерлік іске қосу мен Render HTTPS мекенжайын өз ортаңызда README бойынша тексеріп, тиісті скриншоттарды есепке тіркеңіз.
