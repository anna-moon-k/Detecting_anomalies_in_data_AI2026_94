Ниже готовый **README** в стиле ваших комментариев (коротко и по делу) + проверка соответствия ТЗ.

---

# Fraud Detection ML Service

ML-сервис на FastAPI для поиска мошеннических транзакций (CatBoost).  
Чекпойнт 4: инференс через API, история в PostgreSQL, JWT, Docker.

## Обучение модели

Данные: Kaggle `kartik2112/fraud-detection` (fraudTrain / fraudTest).

Признаки (единый `FeatureBuilder` для train и API):
- сырые: merchant, category, amt, gender, city, state, city_pop, job  
- производные: hour, day_of_week, age, distance_km (haversine)

```bash
# один раз: скачает датасет, обучит CatBoost, сохранит .artifacts/z_v3.cbm
python -m models.main
```

Гиперпараметры и порог (`FRAUD_THRESHOLD=0.85`) — в `.env` / `core/config.py`.  
Метрики: PR-AUC + classification_report при порогах 0.85 / 0.90 / 0.93 / 0.95.

## Структура

```
api/          # маршруты FastAPI
schemas/      # Pydantic v2
services/     # бизнес-логика (ml, auth, db, stats)
db/           # SQLAlchemy ORM + session
core/         # config, FeatureBuilder
models/       # офлайн-обучение CatBoost
alembic/      # миграции
tests/        # pytest + TestClient
```

## Запуск

### 1. Локально

```bash
cp .env.example .env
# поправить JWT_SECRET_KEY и DATABASE_URL при необходимости

pip install -r requirements.txt
# поднять PostgreSQL (или docker compose up db -d)
python -m alembic upgrade head
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Swagger: http://localhost:8000/docs  
Health: http://localhost:8000/health

### 2. Docker Compose (API + Postgres)

```bash
cp .env.example .env
docker compose up --build
```

Миграции применяются при старте контейнера (`alembic upgrade head`).

### Пример запросов

```bash
# инфо
curl http://localhost:8000/info

# инференс
curl -X POST http://localhost:8000/forward \
  -H "Content-Type: application/json" \
  -d '{
    "trans_date_trans_time": "2026-12-20 00:07:25",
    "merchant": "fraud_Kirlin and Sons",
    "category": "personal_care",
    "amt": 125.50,
    "gender": "M",
    "city": "Columbia",
    "state": "SC",
    "city_pop": 333497,
    "job": "Mechanical engineer",
    "dob": "1988-03-19",
    "lat": 33.9659,
    "long": -80.9355,
    "merch_lat": 33.986391,
    "merch_long": -81.200714
  }'

# регистрация + токен
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","email":"demo@example.com","password":"secret12"}'

curl -X POST http://localhost:8000/token \
  -H "Content-Type: application/json" \
  -d '{"username":"demo","password":"secret12"}'

# история (пагинация + фильтр)
curl "http://localhost:8000/history?limit=20&offset=0&prediction=1"

# удаление (JWT)
curl -X DELETE http://localhost:8000/history/1 \
  -H "Authorization: Bearer <TOKEN>"

# статистика + квантили latency (JWT)
curl http://localhost:8000/stats \
  -H "Authorization: Bearer <TOKEN>"
```

## Тесты / линтеры

```bash
pytest -q
python -m ruff check . --fix
python -m mypy .
```

Покрыто: `GET /info`, валидация 422, JWT 401/403, успешный `POST /forward` + запись в историю.

## Маршруты

| Метод | Путь | Auth | Назначение |
|-------|------|------|------------|
| GET | `/info` | — | описание сервиса и модели |
| GET | `/health` | — | готовность БД |
| POST | `/register` | — | регистрация |
| POST | `/token` | — | JWT |
| POST | `/forward` | — | инференс + запись в историю |
| GET | `/history` | — | история (limit/offset/prediction) |
| DELETE | `/history/{id}` | JWT | удаление записи |
| GET | `/stats` | JWT | счётчики + p50/p95/p99 latency |
