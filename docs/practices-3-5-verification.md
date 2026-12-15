# Практики №3–5: проверка BookNest

Дата обновления: 2026-12-12. Источник задания — три методички из
booknest-practices-3-5.zip. Илья (Veissez) — автор и владелец, Арсений (qorvexel) —
внешний ревьюер. Работа сведена в один PR. Слияние не выполняется.

## Итоговая самопроверка и отдельное исправление кода

[Матрица требований, доказательств и оставшегося](practices-3-5-readiness.md)
составлена владельцем Veissez, а не внешним ревьюером. Исходный head этой проверки —
4009330b5487985b273d107ffba8dad21181c1fe. Методичка №3, шаг 4.3 ожидает GET / →
200 и {"message":"Hello World"}; в исходном BookNest этого маршрута не было.
В отдельном [исправлении e7e7e8a](https://github.com/Veissez/booknest-api/commit/e7e7e8a60314917f264b8cad17dda8a25fde37ca)
добавлен только GET /; health/config/version/зависимости/workflow не менялись.
Это изменение кода требует повторного внешнего ревью нового итогового SHA.

[Новый собственный runner](https://github.com/Veissez/booknest-api/actions/runs/48917822954/job/150449154756)
на исходном e7e7e8a завершился успешно: обычная сборка, GET / с ожидаемым JSON
в dev/prod и при остановленной БД; реальный health 200→503→200 без рестарта app,
version=0.2.0/BookNest; dev docs/redoc/openapi=200, prod=404; appuser, штатный
venv, отсутствие .env/.git/локального venv/uv. Docker 29.4.2 / Compose v5.1.3,
проект booknest-root-48917822954, порт 18013. Trap удалил созданные контейнеры,
сеть, том и локальный тег; пустые списки по label и неизменность исходников проверены.
Полные логи — источник результата; это самопроверка владельца, не внешнее ревью.

ADR 001 исправлен: исходное отсутствие защиты явно названо историческим;
текущие protect-main и Required lint/secrets согласованы с CONTRIBUTING и ADR 004.
Статусы ADR 002–004 остаются «Предложено». Исходные внешние результаты Арсения
на 95e0139f и собственный runner на 96de0ca ниже не переписываются.

## Источники и отклонения

В архиве отсутствовали ссылки-шаблоны. Отдельно получены из официального
репозитория andrey-limasov/app-conf: adr-template.md, environment-schema-template.md,
workshop4-materials.md, workshop5-materials.md и github-actions-template.yml.
Это внешние исходники курса, а не содержимое архива. Общие assessment.md,
definition-of-done.md и workshop3-materials.md в архиве отсутствовали;
зачёт по ним не заявляется.

Схема и ADR 002–004 созданы в этом PR. Статусы остаются «Предложено» по поручению
владельца: внешние проверки получены, общая приёмка ещё не закрыта.
Отрицательная проба CI теперь выполнена автором отдельно, см. новый раздел ниже. Оценки чек-листов за ревьюера не заполнены.

При первоначальной публикации GitHub-коннектор отказал в записи (403), а
терминальный push не имел авторизации. Тогда файлы перенесены через браузер после
локальных pre-commit проверок; содержимое удалённого дерева сверено через fetch/diff.
Это история первоначальной публикации, а не описание способа каждого нового коммита.

## Первоначальные собственные проверки автора: Илья (Veissez)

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
Находок истории нет, ротировать нечего. После публикации автор отдельно проверил
историю ветки на 63bb23f: 10 коммитов, no leaks found
([результат](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7635829200)).
Это первоначальные результаты. Новые команды, среда и замеры перечислены отдельно ниже.

## Внешние проверки Арсения (qorvexel)

Исполнитель — Арсений, на его компьютере: Windows, Docker 29.10.1, отдельный клон,
Compose-проект `booknest-review-d69c7d7b`, порт 18003. Все три комментария относятся
к SHA `95e0139f4a0057091bd59111bd928c9c48d3343d`.
Автор прочитал отчёты и перенёс результаты; Docker-запуск не объявляет своим.

| Проверка | Результат внешнего ревьюера | Источник |
|---|---|---|
| Сборка и стек | Успешны, оба healthy. Первые попытки упирались в загрузку PyPI; после VPN завершились без правок проекта | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| БД | /health 200→503→200 после stop/start БД без рестарта app | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| Версия | /version 0.2.0 / BookNest | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| dev/prod | dev /docs=200; prod docs/redoc/openapi=404, /health=200; реальный prod-сервер не разворачивался | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| Runtime | appuser; uv отсутствует | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| Fail-fast образа | Без DATABASE_URL ошибка обязательного поля, exit 1 | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| Повторная сборка с кэшем | 2,2543496 с; первая сборка отдельно по времени не приведена | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291) |
| Baseline Size | 272 966 393 байт | [Размеры и кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947) |
| Multi-stage Size | 209 444 240 байт | [Размеры и кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947) |
| Разница | −63 522 153 байт, около −23,27%; оба по docker image inspect, поле Size | [Размеры и кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947) |
| Кэш после изменения кода | Временный комментарий в main.py: RUN uv sync --locked --no-dev --no-install-project остался CACHED, копирование кода заново | [Размеры и кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947) |
| pre-commit | Все шесть хуков прошли; Gitleaks 8.28.0 из официального релиза, SHA-256 архива совпал | [Хуки и история](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7639152444) |
| История | Отдельный gitleaks git: 11 коммитов, no leaks found | [Хуки и история](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7639152444) |
| Пробный коммит | Реальный git commit с фиктивным API_KEY в leak_probe.py отклонён именно Gitleaks, generic-api-key, exit 1; HEAD прежний | [Хуки и история](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7639152444) |
| Очистка | Контейнеры, сеть, том удалены; main.py восстановлен, временная копия удалена; проба убрана из индекса и с диска; status/cached diff пусты, Test-Path=False | [Контейнеры](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291), [кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947), [проба](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7639152444) |

Размеры сравнивают два Dockerfile с одинаковыми зависимостями и Python. Это **не**
исторические замеры до начала работы. Замер 2,2543496 с не относится автоматически
к отдельной сборке с правкой комментария: для неё время не указано.
По перечисленным контейнерным проверкам и хукам Арсений сообщил отсутствие замечаний.
Общую приёмку практик не закрыл; блокировку merge при красном CI явно не проверял.
Оценки чек-листов схемы/ADR и формальное Approve из этих комментариев не выводятся.

## Новые собственные проверки Veissez, 2026-12-12

Исходный SHA: `96de0ca281d738839c5b2ddbb19497daed91e057` (head PR №3 до этих
документационных изменений). Это отдельные проверки автора, не внешняя приёмка.
Исходные комментарии Арсения и их SHA `95e0139f` выше сохранены.

### Контейнеры на отдельном runner

[Полный успешный прогон](https://github.com/Veissez/booknest-api/actions/runs/48913624776/job/150434989088) выполнен подготовленным автором временным workflow
в [тестовом PR №4](https://github.com/Veissez/booknest-api/pull/4). Head тестового PR
при этом — `b52e79771fe49d1b5df65ccb183f8a250427de68`, но checkout приложения явно
закреплён на `96de0ca281d738839c5b2ddbb19497daed91e057`.
Среда — GitHub-hosted Ubuntu runner, Docker client/server 29.4.2, Compose v5.1.3,
Linux x86_64, отдельный проект `booknest-accept-48913624776`, порт 18003.
В рабочей Linux-среде автора Docker по-прежнему отсутствует; запуск реально выполнен
на runner через Actions, не на компьютере Арсения и не в локальном терминале автора.

- Собран исходный Dockerfile с `--no-cache`; без изменения кода приложения.
- Сначала поднят отдельный стек и создана таблица `cold_start_probe`. Затем
  `docker compose down -v --remove-orphans` удалил том, контейнеры и сеть.
  Проверено отсутствие тома по label проекта. После `up --no-build -d --wait`
  новая БД не содержит контрольную таблицу (`to_regclass(...) IS NULL = t`),
  оба сервиса healthy, `/health` — 200/database=ok. Это холодная инициализация
  БД после удаления данных; сборка выполнена отдельно, `up` использует готовый образ.
- Проверен runtime `/app`: `.env`, `.git`, `venv`, `env` отсутствуют. Перед build
  в локальных `.venv`/`venv` были созданы контрольные файлы LOCAL_VENV_PROBE;
  они не попали в runtime. `/app/.venv/bin/python` и pyvenv.cfg существуют:
  это штатные зависимости из builder, не случайно скопированный локальный venv.
  Пользователь image.Config.User — appuser, `shutil.which("uv")` — None.
- После временного комментария main.py шаг `RUN uv sync --locked --no-dev
  --no-install-project` CACHED, `COPY . .` выполнен заново. Исходник восстановлен,
  `git diff --exit-code` успешен. Проверены также отказ/восстановление БД и prod
  (docs/redoc/openapi=404, health=200).
- Trap выполнил `down -v --remove-orphans --rmi local`, удалил baseline-тег;
  итоговые списки контейнеров, томов и сетей с label проекта пусты. На runner
  не затрагивались другие проекты; сам runner одноразовый.

Новые значения `docker image inspect Size` на runner: baseline **70 146 460**,
runtime **50 950 758** байт. Это факты другого Docker/image store и другого момента
сборки; они не заменяют Windows-замеры Арсения 272 966 393/209 444 240 байт.
Сравнение времени baseline и runtime не доказывает ускорение: base/runtime build
выполнены последовательно с разным состоянием уже скачанных образов.

### Безопасная отрицательная проба CI

[Зафиксированное наблюдение](https://github.com/Veissez/booknest-api/pull/4#issuecomment-7641393660): тестовый PR №4 направлен в main,
head `b52e79771fe49d1b5df65ccb183f8a250427de68`; отдельный ci_negative_probe.py
с намеренным неиспользуемым импортом дал Ruff F401, lint failure, secrets success
([красный CI](https://github.com/Veissez/booknest-api/actions/runs/48913624762)).
В браузере под владельцем Veissez lint имел Required, кнопка `Merge pull request`
была disabled, при этом acceptance завершился успешно. Сам запрос merge не
выполнялся. Это подтверждает блокировку штатного действия в UI при красном
обязательном lint; отказ REST merge отдельно не проверялся. Bypass не использован,
[protect-main](https://github.com/Veissez/booknest-api/rules/29328633) и права не менялись.
Пробный файл/workflow находились только в тестовой ветке, в PR №3 не вносятся.
После обоих прогонов тестовый PR №4 закрыт без merge, ветка
`test/acceptance-96de0ca` удалена. Логи и ссылки на исходные SHA сохранены.

### Новые измерения команд

Единичные wall-clock замеры `time.monotonic` вокруг subprocess; прошлые времена
не восстанавливаются. Linux-клон приложения на `96de0ca`, Python 3.12.16,
uv 0.13.13, gitleaks 8.28.0. Все команды завершились с кодом 0.

| Проверка | Команда | Секунды | Что ловит / условия |
|---|---|---:|---|
| Ruff | uv run ruff check . | 4,981485 | Lint; включает первую установку окружения/скачивание пакетов |
| Формат | uv run ruff format --check . | 0,073601 | Форматирование; 11 файлов |
| Типы | uv run mypy . | 2,109674 | 2 исходных файла |
| Хуки | uv tool run --from pre-commit==4.5.1 pre-commit run --all-files | 31,048940 | Все 6 Passed; включает начальную установку окружений; staged-скан не равен истории |
| История | gitleaks git . --redact --no-banner --no-color -v | 0,412534 | 17 коммитов полного клона, no leaks found; не результат прежнего клона Арсения |

Отдельные замеры контейнерных команд в указанном Actions runner:

| Проверка | Команда | Секунды | Условия |
|---|---|---:|---|
| Compose config | docker compose config --quiet | 0,129476 | До сборки |
| Полная сборка runtime | docker compose build --no-cache --progress plain | 9,334272 | PostgreSQL скачан заранее, загрузки Python/uv внутри build включены |
| Сборка baseline | docker build --no-cache -f docs/Dockerfile.baseline -t booknest-accept:baseline . | 4,209568 | После runtime; общий base уже скачан |
| Холодный старт БД | docker compose up --no-build -d --wait --wait-timeout 180 | 11,406232 | После down -v, без сборки |
| Health | curl --fail-with-body -sS http://localhost:18003/health | 0,041766 | Настоящая БД, HTTP 200 |
| Version | curl --fail-with-body -sS http://localhost:18003/version | 0,006587 | 0.2.0 / BookNest |
| Runtime inventory | docker compose exec -T app python -c ... | 0,165105 | Исходная команда полностью в workflow/log |
| Rebuild после комментария | docker compose build --progress plain | 0,481752 | Установка зависимостей CACHED |

Эти сборки и проверки — новые фактические данные; нельзя называть их исторической
первой сборкой проекта. Локальные команды и job CI имеют разный состав и стартовое
состояние: экономия времени не вычислялась. Замеры оформлены также в [issue №5 «Ручные проверки перед merge»](https://github.com/Veissez/booknest-api/issues/5). Прежние прогнозы CI ниже остаются историческими.

## Предсказание до первого CI-прогона

Историческая запись до первого запуска, сохранена без подмены прогнозов результатами.

| Job / шаг | Локально | Ожидается в CI |
|---|---|---|
| lint / sync --locked | Passed | Зелёный при доступном PyPI |
| lint / Ruff check | Passed | Зелёный |
| lint / Ruff format --check | Passed | Зелёный |
| lint / mypy | Passed, плагин Pydantic включён | Зелёный |
| secrets / gitleaks dir | Локально история/staged проверены, dir не запускался | Зелёный на snapshot, не проверяет всю историю |

Если ранний шаг lint падает, последующие шаги этого job не выполняются;
secrets независим. Фактические результаты приведены ниже.

### Фактические результаты GitHub Actions

| Прогон | SHA ветки | lint | secrets | Интерпретация |
|---|---|---|---|---|
| [Первый](https://github.com/Veissez/booknest-api/actions/runs/48881140924) | 63bb23f | success, 10 с | success, 5 с | Сразу зелёный, прогноз совпал |
| [После CONTRIBUTING](https://github.com/Veissez/booknest-api/actions/runs/48886819058) | 95e0139f | success, 16 с | success, 8 с | Оба job Required в PR |
| [После внешних отчётов](https://github.com/Veissez/booknest-api/actions/runs/48911305086) | 96de0ca | success, 10 с | success, 12 с | Исходный SHA новых технических проверок |

Времена — длительности job по интерфейсу GitHub, не отдельных команд. Автор прочитал
логи/статусы Actions: --locked, Ruff check/format, mypy и gitleaks dir успешны.
CI сканирует snapshot, не всю историю и не заменяет Docker-запуск.
Первоначально ручное время отдельно не измерялось; новые измерения выше.
Экономия времени не заявляется.
Новый документационный коммит проверяется отдельным прогоном; ссылка и результат
фиксируются в актуальном описании PR после его завершения.

### Действующая защита main

[protect-main](https://github.com/Veissez/booknest-api/rules/29328633) активен с 2026-12-12 только для refs/heads/main:
удаление и force push запрещены, изменения через PR, обсуждения должны быть разрешены,
lint/secrets обязательны с источником GitHub Actions (integration_id=15368).
Bypass пуст, current_user_can_bypass=never, up-to-date выключен, required approvals=0.
Автор проверил состояние через API ([фиксация](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7636612190));
в этой правке документации настройки и права не меняются.
Внешнее Approve qorvexel без write не засчитывается в число required approvals:
владелец проверяет договорённость внешнего approval вручную.
Конфигурация и зелёные прогоны подтверждены; [отрицательная проба](https://github.com/Veissez/booknest-api/pull/4#issuecomment-7641393660)
теперь выполнена отдельно в PR №4 без merge/bypass.

## Команды для повторной контейнерной проверки

Ниже — инструкция для повторения. Она не означает нового запуска автора;
выполненные Арсением пункты и границы подтверждения перечислены выше.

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
docker image inspect booknest:baseline booknest:review --format '{{.RepoTags}} {{.Size}}'
```

Запишите **одинаковую колонку** размера для обоих образов. Размеры не обязаны
совпасть с чужим проектом; результаты Арсения приведены выше, новый замер при повторении фиксируется отдельно.
Для кэша временно добавьте комментарий в main.py, повторите вторую сборку:
слой RUN uv sync должен быть CACHED. Верните комментарий, проверьте чистый git status.
Запишите длительность обеих сборок по факту, отдельно от сетевых повторов.

После фиксации результатов удалите только созданный тестовый стек:

```bash
docker compose down -v
docker compose ps -a
git status --short
```

Арсений уже выполнил pre-commit и пробу ключом (см. выше). При повторении используйте
заведомо фиктивное значение. Не отправляйте пробу в репозиторий.

## Что остаётся до приёмки всех практик

- Повторное внешнее ревью актуальных документов и общая приёмка. Собственные
  дополнительные проверки автора не являются внешней приёмкой его работы.
- Проверки основной ветки после будущей интеграции и учебные пункты, требующие
  действий участников/преподавателя, сейчас не заявляются выполненными.
- Холодный старт, runtime и блокировка UI merge при красном lint закрыты новыми
  фактическими проверками выше. Историческая первая сборка не измерялась;
  вместо неё приведены новые no-cache замеры без подмены старых результатов.
- ADR 002–004 остаются «Предложено»; перевод статусов требует отдельного решения
  после применимых проверок и ревью. В текущей задаче статусы не меняются.

PR №3 остаётся открытым, ничего не сливается. В последней самопроверке кроме
документов добавлен GET /, изменение кода выделено выше. Зависимости, постоянный
workflow, защита и права не менялись. Одноразовые workflows размещались только
в отдельных закрываемых тестовых PR; они не входят в PR №3. Отдельный merge и учебная демонстрация преподавателю
в эту задачу не входят.
