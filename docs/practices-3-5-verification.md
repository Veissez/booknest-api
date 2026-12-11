# Практики №3–5: проверка BookNest

Дата подготовки: 2026-12-12. Источник задания — три исходные методички из
booknest-practices-3-5.zip. Разработчик один, Veissez; qorvexel — внешний ревьюер.
Работа сведена в один PR по заданию владельца. Слияние не выполняется.

## Источники и отклонения

В архиве отсутствовали ссылки-шаблоны. Отдельно получены из официального
репозитория andrey-limasov/app-conf: adr-template.md, environment-schema-template.md,
workshop4-materials.md, workshop5-materials.md и github-actions-template.yml.
Это внешние исходники курса, а не содержимое архива. Общие assessment.md,
definition-of-done.md и workshop3-materials.md в архиве отсутствовали;
зачёт по ним не заявляется. Их отсутствие не мешает подготовленным шагам.

Схема и ADR 002–004 созданы здесь, а не получены из прошлых PR воркшопов.
ADR остаются «Предложено»: Docker и внешнее ревью ещё не завершены.
Разделы за внешнего ревьюера не заполнены. Фиктивные роли/авторы не добавлялись.

GitHub-коннектор отказал в записи (403 Resource not accessible by integration),
терминальный push не имеет авторизации. Публикация подготовлена через
авторизованный браузер; это отклонение от обычного git push. Локальные файлы
предварительно проходят установленные pre-commit хуки, после переноса требуется
сверка удалённого дерева с локальным. Удалённые SHA не равны локальным коммитам.

## Фактически выполнено локально

Среда: Linux, CPython 3.12.16, uv 0.13.13, pre-commit 4.5.1, gitleaks 8.28.0.
Бинарник gitleaks загружен из официального релиза, SHA-256 сверен с checksums.
Docker отсутствует (`command -v docker` не находит программу).

| Проверка | Результат |
|---|---|
| uv sync, затем uv sync --locked | Зависимости и lock согласованы, 25 packages resolved |
| uv run ruff check . | All checks passed |
| uv run ruff format --check . | Файлы отформатированы |
| uv run mypy . | Success, 2 исходных файла |
| pre-commit validate-config / install | Конфигурация валидна, хук установлен |
| Коммиты кода через pre-commit | Все применимые базовые хуки и gitleaks Passed |
| gitleaks git до новых коммитов | 5 commits scanned, no leaks found |
| Пробный фиктивный API_KEY | Коммит заблокирован gitleaks, generic-api-key, exit 1 |
| Очистка пробы | HEAD не изменился, файл удалён, индекс пуст |
| Старт без DATABASE_URL | Exit 1, Field required, сервер не стартует |
| Пустой DATABASE_URL | Exit 1, minimum length validation |
| APP_ENV=other / DB_CONNECT_TIMEOUT=0 | Exit 1, ошибочное поле названо, input_value отсутствует |
| Реальный HTTP в dev | /version 200; /health 503 при отказе соединения; docs/redoc/openapi 200 |
| Реальный HTTP в prod | /version 200; /health 503; docs/redoc/openapi 404 |
| Логи при отказе подключения | URI и пользователь подключения не выводятся |
| Контракт успешного health с mock psycopg | SELECT 1, выход из контекста, HTTP-body healthy/ok; это НЕ запуск PostgreSQL |
| .env в отслеживаемых файлах и истории | Нет |

Результат 200 от **настоящего PostgreSQL** здесь не получен. Mock проверяет лишь
контракт обработчика и не заменяет БД, Docker или внешнюю воспроизводимость.
Процессы локального HTTP-сервера остановлены. Пробного секрета в истории нет.
Находок истории нет, ротировать нечего; финальный скан после коммитов — в PR.

## Предсказание до первого CI-прогона

| Job / шаг | Локально | Ожидается в CI |
|---|---|---|
| lint / sync --locked | Passed | Зелёный при доступном PyPI |
| lint / Ruff check | Passed | Зелёный |
| lint / Ruff format --check | Passed | Зелёный |
| lint / mypy | Passed, плагин Pydantic включён | Зелёный |
| secrets / gitleaks dir | Локально история/staged проверены, dir не запускался | Зелёный на snapshot, не проверяет всю историю |

Если ранний шаг lint падает, последующие шаги этого job не выполняются;
secrets независим. Фактический результат и длительности фиксируются в PR.

## Контейнерная приёмка: ожидает выполнения

Используйте **отдельный клон** и отдельное имя проекта, не рабочую БД.
Запишите SHA (`git rev-parse HEAD`), Docker/Compose версии и исполнителя.
По README создайте .env с новым собственным паролем; не выводите его.
В bash задайте `export COMPOSE_PROJECT_NAME=booknest-peer-check`, в PowerShell
`$env:COMPOSE_PROJECT_NAME="booknest-peer-check"`; убедитесь, что имя ещё не занято.
Команды одинаковы, кроме curl.exe в PowerShell:

```bash
docker compose config --quiet
docker compose down -v
docker compose up --build -d --wait --wait-timeout 180
docker compose ps
curl -i http://localhost:8000/health
docker compose stop db
curl -i http://localhost:8000/health
docker compose start db
curl -i http://localhost:8000/health
docker compose exec -T app whoami
docker compose exec -T app sh -c 'if command -v uv; then exit 1; else echo uv-absent; fi'
docker compose exec -T app ls -a /app
```

Ожидается 200→503→200, appuser, uv-absent; в /app нет .env, .git, venv;
/app/.venv существует — это специально собранное окружение, не локальный venv.

Проверка fail-fast готового образа:

```bash
docker build -t booknest:review .
docker run --rm booknest:review
```

Последняя команда должна завершиться ненулевым кодом с database_url Field required.
Затем проверьте все три документационных URL в dev/prod по README.

Сравнение размера: docs/Dockerfile.baseline — single-stage из локального
коммита aab5823 до усиления runtime. Это исходник для сравнения, не ранее измеренный образ.
Тот же lock и Python, uv остаётся в baseline, root; runtime — multi-stage/appuser.

```bash
docker build --progress=plain -f docs/Dockerfile.baseline -t booknest:baseline .
docker build --progress=plain -t booknest:review .
docker image ls booknest
```

Запишите **одинаковую колонку** размера для обоих образов. Размеры не обязаны
совпасть с чужим проектом; числа до/после здесь пока не измерены.
Для кэша временно добавьте комментарий в main.py, повторите вторую сборку:
слой RUN uv sync должен быть CACHED. Верните комментарий, проверьте чистый git status.
Запишите длительность обеих сборок по факту, отдельно от сетевых повторов.

После фиксации результатов удалите только созданный тестовый стек:

```bash
docker compose down -v
docker compose ps -a
git status --short
```

Внешний ревьюер отдельно выполняет pre-commit и пробу ключом по методичке №4
или с собственным заведомо фиктивным значением. Не коммитьте и не push пробу.

## Что остаётся до приёмки всех практик

- Реальный Docker: холодный старт, PostgreSQL, кэш, runtime, dev/prod, fail-fast, размеры.
- Внешнее ревью и собственный запуск qorvexel, ответы на замечания.
- Техническая защита main и отрицательная проба CI с подтверждением blocked merge.
- Замеры CI/ручных проверок, вопросы ревью и ссылки на отчёты — только по факту.
- ADR 002–004 переводятся в «Принято» после применимых проверок и ревью.

Отдельный merge и учебная демонстрация преподавателю в эту задачу не входят.
