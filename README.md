# ACO Route Optimization API

REST API для оптимизации маршрутов доставки на базе **модифицированного муравьиного алгоритма (ACO)** для задачи ориентирования (Orienteering Problem) с временным лимитом, обязательными и дополнительными заказами.

## Стек

- Python 3.10+
- FastAPI + Pydantic v2
- NumPy
- Redis (кэш + Celery broker)
- Celery (асинхронные задачи для >50 заказов)
- Docker + docker-compose

## Быстрый старт

### Docker (рекомендуется)

```bash
docker-compose up --build
```

> **Примечание:** если папка проекта называется кириллицей (например, `курсовая`), Docker Compose может выдать `project name must not be empty`. В `docker-compose.yml` задано явное имя проекта `aco-route-api`. Альтернатива: `COMPOSE_PROJECT_NAME=aco-route-api docker-compose up --build`.

API будет доступен на `http://localhost:8000`.  
Swagger UI: `http://localhost:8000/docs`

### Локальный запуск

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Для Celery worker (опционально):

```bash
celery -A app.celery_app.celery_app worker --loglevel=info
```

## Эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/health` | Проверка работоспособности |
| POST | `/optimize` | Запуск оптимизации маршрута |
| GET | `/optimize/{task_id}` | Результат асинхронной задачи |
| POST | `/compute_matrix` | Матрица времени по координатам |
| GET | `/docs` | Swagger UI |

## Примеры запросов

### Health check

```bash
curl http://localhost:8000/health
```

### Оптимизация маршрута

```bash
curl -X POST http://localhost:8000/optimize \
  -H "Content-Type: application/json" \
  -d "{
    \"depot\": {\"id\": 0, \"latitude\": 55.751244, \"longitude\": 37.618423},
    \"orders\": [
      {\"id\": 1, \"latitude\": 55.752244, \"longitude\": 37.619423, \"service_time\": 300, \"priority\": 10, \"mandatory\": true},
      {\"id\": 2, \"latitude\": 55.753244, \"longitude\": 37.620423, \"service_time\": 200, \"priority\": 5, \"mandatory\": false},
      {\"id\": 3, \"latitude\": 55.750244, \"longitude\": 37.617423, \"service_time\": 250, \"priority\": 8, \"mandatory\": true}
    ],
    \"time_limit\": 3600
  }"
```

### Вычисление матрицы времени

```bash
curl -X POST http://localhost:8000/compute_matrix \
  -H "Content-Type: application/json" \
  -d "{
    \"locations\": [
      {\"id\": 0, \"latitude\": 55.75, \"longitude\": 37.61},
      {\"id\": 1, \"latitude\": 55.76, \"longitude\": 37.62}
    ],
    \"speed_kmh\": 36
  }"
```

## Вызов из браузера (JavaScript/TypeScript)

```typescript
async function optimizeRoute() {
  const response = await fetch("http://localhost:8000/optimize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      depot: { id: 0, latitude: 55.751244, longitude: 37.618423 },
      orders: [
        {
          id: 1,
          latitude: 55.752244,
          longitude: 37.619423,
          service_time: 300,
          priority: 10,
          mandatory: true,
        },
      ],
      time_limit: 3600,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail?.message ?? "Optimization failed");
  }

  const result = await response.json();
  console.log("Route:", result.route.sequence);
  console.log("Total priority:", result.route.total_priority);
  return result;
}
```

## Алгоритм ACO

Реализация соответствует главе 2 курсовой работы:

- **Вероятность перехода:** `P_ij = (τ_ij^α · η_ij^β · p_j^γ) / Σ(...)`, где `η_ij = 1/(c_ij + s_j)`
- **Проверка сытости:** `T_current + c_ij + s_j + c_j,depot ≤ T_max`
- **Обновление феромона:** испарение `τ ← (1-ρ)τ`, отложение `Δτ = Q · P_total / L_total`
- **Параметры по умолчанию:** `n_ants=20`, `α=1`, `β=2`, `γ=2`, `ρ=0.5`, `iterations=200`

Параметры настраиваются через переменные окружения (см. `app/config.py`).

## Тестирование

```bash
pip install -r requirements.txt
pytest -v --cov=app --cov-report=term-missing
```

Минимальное покрытие ключевой логики: optimizer, validation, API endpoints.

## Структура проекта

```
app/
├── main.py              # FastAPI приложение
├── config.py            # Pydantic Settings
├── models.py            # Схемы запросов/ответов
├── optimizer.py         # AntColonyOptimizer
├── celery_app.py        # Celery tasks
├── dependencies.py
├── routes/
│   ├── health.py
│   └── optimize.py
├── services/
│   ├── matrix.py
│   ├── cache.py
│   └── optimization.py
└── utils/
    └── geometry.py
tests/
├── conftest.py
├── test_optimizer.py
└── test_api.py
```

## Переменные окружения

| Переменная | По умолчанию | Описание |
|------------|--------------|----------|
| `REDIS_URL` | `redis://redis:6379/0` | URL Redis для кэша |
| `USE_REDIS` | `true` | Использовать Redis (иначе in-memory) |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Celery broker |
| `N_ANTS` | `20` | Число муравьёв |
| `MAX_ITERATIONS` | `200` | Макс. итераций ACO |
| `DEFAULT_SPEED_KMH` | `10` | Скорость для евклидовой матрицы |
