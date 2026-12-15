# Участие в BookNest

Один разработчик — Veissez; внешний ревьюер — qorvexel. Дополнительные права записи
ради ревью не выдаются. GitHub Flow: рабочая ветка → PR в main → внешнее ревью.
Работайте в `feature/…`, `bugfix/…`, `chore/…` или `docs/…`; сообщения — Conventional Commits.
См. [ADR 001](docs/adr/001-branching-strategy.md).

Перед push прочитайте весь diff, выполните `git diff --check origin/main...HEAD`,
проверьте отсутствие .env, паролей и окружений. Зависимости меняются через `uv add`,
dev-инструменты — `uv add --dev`; pyproject.toml и uv.lock коммитятся вместе.
Установка из чистого клона — `uv sync --locked`.

## Как запустить линтеры локально

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy .
```

Формат исправляется `uv run ruff format .`, затем отдельный коммит `style:`.
Установите локальные хуки по README. Не используйте `--no-verify` или SKIP для обхода.
Хуки в новом клоне не устанавливаются автоматически.

## Ревью и защита main

PR содержит цель, инструкции, ожидаемые результаты и отдельно фактически выполненные
проверки со средой. Для контейнерных изменений нужен холодный запуск по README,
проверка отказа/восстановления БД и ограничения runtime. Отвечайте на каждое замечание,
не закрывайте обсуждение без подтверждения ревьюера. После изменения diff требуется
повторное внешнее approval. Force push не используется.

С 2026-12-12 действует активный [ruleset protect-main](https://github.com/Veissez/booknest-api/rules/29328633)
только для `refs/heads/main`. Сохранённое состояние проверено через GitHub API:

| Правило | Фактическое состояние |
|---|---|
| Удаление main | Запрещено (`deletion`) |
| Force push | Запрещён (`non_fast_forward`) |
| Изменения основной ветки | Через PR (`pull_request`) |
| Обсуждения ревью | Должны быть разрешены до слияния |
| Required checks | `lint`, `secrets`; источник GitHub Actions, integration_id=15368 |
| Up-to-date | Не требуется (`strict_required_status_checks_policy=false`) |
| Bypass | Пустой список; для владельца API возвращает `current_user_can_bypass=never` |
| Required approvals | `0`; обязательное внешнее approval остаётся договорённостью процесса |

Другие правила и права доступа в этой задаче не менялись. Создание/обновление веток
не запрещено отдельными правилами Restrict creations/updates; линейная история,
Code Owners, подписи коммитов и approval последнего push не требуются.
Правило дополнительных approvals для unattributed Copilot PR оставлено с умолчанием
GitHub; при required approvals=0 оно не действует.

### Внешнее Approve от qorvexel

Страница Manage access на дату проверки показывает 0 collaborators: qorvexel не
получал дополнительных прав записи. Он может оставить ревью публичного PR, однако
его Approve **без write не засчитывается в число обязательных approvals GitHub**:
[правила GitHub для required reviews](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-a-pull-request-before-merging).
При текущем required approvals=0 технического барьера по числу approvals нет.
Владелец вручную проверяет актуальное внешнее Approve qorvexel и устранение замечаний;
зелёный CI и доступная кнопка Merge не заменяют эту договорённость.

Подтверждены конфигурация ruleset и [отрицательная проба красного lint](https://github.com/Veissez/booknest-api/pull/4#issuecomment-7641393660):
в тестовом PR №4 Required lint отказал с F401, кнопка merge disabled для владельца.
Запрос merge не выполнялся, bypass не использован, защита и права не менялись.

### Выполненное и оставшееся по PR №3

Арсений (qorvexel) на своём компьютере проверил SHA `95e0139f`:
[контейнерный запуск](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291), [размеры и кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947),
[хуки, историю и пробный коммит](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7639152444). Эти внешние результаты учитываются
со ссылками в [отчёте](docs/practices-3-5-verification.md); автор не называет их
своими запусками. Собственные проверки автора и результаты Actions перечислены отдельно.

Активный protect-main и зелёные [прогон 1](https://github.com/Veissez/booknest-api/actions/runs/48881140924) / [прогон 2](https://github.com/Veissez/booknest-api/actions/runs/48886819058)
подтверждены. Дополнительно Veissez проверил `96de0ca` в [отдельном Actions runner](https://github.com/Veissez/booknest-api/actions/runs/48913624776/job/150434989088):
холодный старт после down -v и отсутствие .env/.git/локального venv в runtime;
штатный /app/.venv из builder допустим. Отрицательная UI-проба merge выполнена
в тестовом PR №4. Выполнены новые измерения минимум пяти команд, результаты —
в отчёте. Это собственные проверки автора, не новое внешнее approval.
Остаются повторное внешнее ревью документов и общая приёмка по процессу.
Статусы ADR 002–004 остаются «Предложено». PR №3 открыт, слияние запрещено.

### Итоговая самопроверка владельца

[Матрица требований](docs/practices-3-5-readiness.md) отдельно показывает выполненные
технические пункты, ограничения и учебные шаги после будущей интеграции.
При сверке добавлен GET / по шагу 4.3 методички №3; его новый SHA и runner приведены
в отчёте. Это собственное исправление/проверка Veissez, не внешнее Approve qorvexel.
До слияния нужны новое внешнее ревью кода и документов, разрешение замечаний и CI.

## Тесты

В подготовке PR №12 включены lint, secrets, test и build; publish — только push main.
Тесты используют отдельный PostgreSQL 16; локально нужен DATABASE_URL этой тестовой БД.

```bash
uv run python -m pytest -q --cov=main --cov=settings --cov=app_logging --cov=request_logging --cov=deploy --cov-report=term-missing --cov-fail-under=60
```

Порог 60% применяется к четырём модулям приложения и Python-коду deploy.
Shell и внешняя серверная приёмка не входят в этот процент. Не подменяйте реальные
отказ/восстановление БД и откат моделями из unit-тестов. Результаты Actions и Veissez
на VPS фиксируются отдельно со своими SHA и ссылками. Исторический отчёт практик №3–5
сохраняется, но не закрывает новое ревью или приёмку нового SHA.
Предупреждение httpx пока не устранено.

Текущая рабочая ветка — deploy/shared-vps; её draft PR №12 включает основу №3.
Сначала актуальное ревью qorvexel, устранение замечаний и решение о порядке интеграции.
Запрещено автоматически сливать/закрывать №3 или объявлять ADR принятым.
Серверные действия — по [инструкции](docs/deployment-shared-vps.md) и
[ADR 006](docs/adr/006-production-environment.md); состояния «план» и «выполнено» разделяются.

Слияние возможно только после актуального внешнего approval, устранения замечаний
и применимых проверок. Способ — Create a merge commit. До ревью и отдельного решения
по интеграции PR №12/№3 слияние не выполняется; защита и права не меняются.
