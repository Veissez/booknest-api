# BookNest

Учебный API для ведения списка книг: название, автор и статус чтения.
CRUD книг пока не реализован. Версия приложения — `0.2.0`, источник — `main.py`.

| Метод и путь | Успех | При ошибке / в prod |
|---|---|---|
| `GET /` | `200`, `{"message":"Hello World"}` | Ответ одинаков в dev/prod, не обращается к БД |
| `GET /health` | `200`, `{"status":"healthy","database":"ok"}` после `SELECT 1` в PostgreSQL | `503`, `{"status":"unhealthy","database":"unavailable"}` |
| `GET /version` | `200`, `{"version":"0.2.0","team":"BookNest"}` | Ответ одинаков в dev/prod |
| `GET /docs`, `/redoc`, `/openapi.json` | `200` в dev | `404` в prod |

## Запуск через Docker Compose

Нужны Docker с Compose v2 (`docker compose version`) и свободный порт 8000.
PostgreSQL 16 доступен только в сети Compose, порт 5432 на хост не публикуется.
Ветка практик до слияния: `deploy/shared-vps`.

```bash
git clone --branch deploy/shared-vps https://github.com/Veissez/booknest-api.git
cd booknest-api
cp .env.example .env
```

PowerShell: вместо `cp` используйте `Copy-Item .env.example .env`.
Откройте `.env`, замените `changeme` собственным паролем из латинских букв и цифр.
Пароль не коммитьте и не присылайте в ревью. Если порт занят, задайте `APP_PORT=8001`.

```bash
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 180
docker compose ps
curl -i http://localhost:8000/health
curl -i http://localhost:8000/version
```

В PowerShell используйте `curl.exe`. При изменении APP_PORT измените порт в URL.
Ожидается: оба сервиса `healthy`, ответы API — из таблицы выше.
Первый запуск требует сети для загрузки образов и пакетов. Ошибка запуска:
`docker compose logs app` и `docker compose logs db`; не публикуйте секреты.
`docker compose config` без `--quiet` раскрывает подставленный пароль.

Проверка отказа БД (приложение не перезапускать):

```bash
docker compose stop db
curl -i http://localhost:8000/health
docker compose start db
curl -i http://localhost:8000/health
```

После stop ожидается 503, после восстановления — 200; при старте БД повторите запрос
через несколько секунд. `depends_on` обеспечивает готовность при первом запуске,
а обработчик `/health` создаёт новое соединение на каждый запрос.

Режим prod: установите `APP_ENV=prod` в `.env`, выполните
`docker compose up -d --wait --wait-timeout 180`. `/docs`, `/redoc`, `/openapi.json`
должны вернуть 404, `/health` — 200. Верните `APP_ENV=dev` той же командой.
Переменная терминала имеет приоритет над `.env`: перед проверкой уберите старое
переопределение (`unset APP_ENV` в bash, `Remove-Item Env:APP_ENV -ErrorAction SilentlyContinue`
в PowerShell).

Остановка с сохранением данных: `docker compose down`.
**Удаление данных этой тестовой базы:** `docker compose down -v`.
Для холодной проверки сначала выполните `down -v`, затем команду запуска выше;
используйте отдельный клон/Compose-проект, чтобы не удалить чужие данные.

## Локальная разработка без Docker

Python **3.12** выбран для проекта, Docker и CI; прежний минимум 3.10 заменён.
Менеджер — uv **0.13.13**, установка: [официальная инструкция](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv sync --locked
```

База из Compose недоступна с хоста. Обычный рабочий запуск — через Compose.
Без `DATABASE_URL` команда `uv run uvicorn main:app` завершается при импорте настроек:
`database_url / Field required`. Пустая строка также запрещена.
При отдельной локальной PostgreSQL задайте её URL через переменную окружения
`DATABASE_URL` и запустите `uv run uvicorn main:app --reload`; URL не хранится в коде.
При заданном URL недоступной базы сервер стартует, `/health` возвращает 503.
Параметры, значения по умолчанию и границы описаны в [ADR 003](docs/adr/003-configuration.md).

## Проверки и ревью

До первого коммита установите pre-commit и **gitleaks 8.28.0** как программу в PATH:

```bash
uv tool install pre-commit==4.5.1
pre-commit install
pre-commit run --all-files
uv run ruff check .
uv run ruff format --check .
uv run mypy .
```

Сканер устанавливается из [официального релиза](https://github.com/gitleaks/gitleaks/releases/tag/v8.28.0):
выберите архив своей ОС/архитектуры, проверьте SHA-256 по
`gitleaks_8.28.0_checksums.txt`, распакуйте бинарник в каталог из PATH.
`gitleaks version` должен вывести `8.28.0`. Без него хук завершится ошибкой;
Docker для локального хука не нужен. Инструкции Linux/macOS/PowerShell есть в
[шаге 3.2 методички №4](https://github.com/andrey-limasov/app-conf/blob/main/practices/practice4/practice-4-guide.md).

`pre-commit run --all-files` проверяет базовые хуки, но gitleaks с `--staged`
проверяет только индекс. Для полной истории отдельно:

```bash
gitleaks git . --redact --no-banner --no-color -v
```

В ветке подготовки №12 CI запускает `lint`, `secrets`, `test`, `build` на PR в main
и push в main. `test` использует отдельный PostgreSQL 16, `build` ждёт все три проверки.
`publish` работает только на push main и публикует полный SHA-тег в GHCR.
`secrets` сканирует текущие файлы; полная история проверяется отдельно локально.
Это не утверждение, что подготовленные изменения уже вошли в main.
Порядок изменений: [CONTRIBUTING.md](CONTRIBUTING.md).
Результаты и оставшиеся пункты: [проверки практик](docs/practices-3-5-verification.md)
и [итоговая таблица самопроверки](docs/practices-3-5-readiness.md).
Наличие workflow само по себе не включает техническую блокировку merge.

## OpenAPI

[Снимок схемы](docs/openapi.json) сформирован из app.openapi().
[Swagger UI в dev](http://localhost:8000/docs) доступен при APP_ENV=dev;
при другом APP_PORT замените порт. В prod /docs, /redoc, /openapi.json возвращают 404.
Снимок нужно обновлять после изменения API; tests/test_openapi.py сверяет dev/prod и файл.
Сохранённая схема публична в репозитории. Наличие снимка не доказывает публичный запуск.

## Тесты

Нужны uv sync --locked и отдельная доступная PostgreSQL 16, адрес которой передан в
DATABASE_URL. Не используйте prod-БД PCPulse или BookNest для тестового стека.

```bash
uv run python -m pytest -q --cov=main --cov=settings --cov=app_logging --cov=request_logging --cov=deploy --cov-report=term-missing --cov-fail-under=60
```

Проверяются маршруты, Request ID, настройки, настоящий SELECT 1 и health=200,
имитация отказа БД/503 и сокрытие текста ошибки, файловые логи/ротация,
защитные отказы скрипта, DNS fail-closed запускателя и OpenAPI.
Часть проверок моделирует зависимости; реальный deploy/rollback ими не заменяется.
Покрытие включает четыре модуля приложения и Python-код deploy, не shell-скрипт.
Наличие строкового покрытия не доказывает проверку всех сценариев.
Предупреждение TestClient о httpx остаётся открытым, а не скрывается фильтром.

## Подготовка общего VPS — PR №12

[ADR 006](docs/adr/006-production-environment.md) — «Предложено».
[Инструкция общего VPS](docs/deployment-shared-vps.md) описывает план и проверки.
PR №12 включает открытую основу №3: до отдельного решения не сливать и не закрывать №3.
Текущий публичный BookNest ещё не развёрнут. DNS целевого имени
booknest.48-102-160-127.sslip.io на VPS возвращает 48.102.160.127, но это не приёмка URL.
Существующий Caddy и PCPulse должны продолжать работать; второй proxy на 80/443 не нужен.
Продовый Compose использует уникальный сервис booknest-app, отдельные db/тома и пароль;
внутренние порты наружу не публикуются.

Собственные прогоны Veissez и Actions описаны в ADR со своими SHA; прежние проверки
qorvexel на PR №3 не считаются новым ревью №12. Публикация образа из main, реальный
pull, TLS, restart/DB-failure/recreate/rollback, замеры и внешняя приёмка ещё ожидаются.
Alembic/миграции не реализованы: этот входной пробел практики №6 нужно решить отдельно,
не объявляя все практики завершёнными.
