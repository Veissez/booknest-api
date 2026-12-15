# ADR 004: Базовый CI BookNest

## Статус

Предложено. Защита main активна, lint/secrets обязательны; отдельная отрицательная
проба блокировки UI merge при красном lint выполнена в тестовом PR №4. Общая приёмка не закрыта,
сам факт зелёного CI не делает ADR принятым.

## Дата

2026-12-12

## Участники принятия решения

Veissez — автор; qorvexel — приглашённый внешний ревьюер.

## Контекст

Нужны воспроизводимые проверки без зависимости от установленного локального хука.
Объединённый PR реализует практики №3–5 из main, поэтому включает также pre-commit
практики №4; это отличие от последовательных отдельных PR методички.
Официальный github-actions-template.yml не был в архиве и получен отдельно из
репозитория курса. Он адаптирован, самостоятельно составленным шаблоном не заменён.

## Рассмотренные варианты

| Критерий | A: хуки + вручную | B: один pre-commit-job + build | C: отдельные стадии |
|---|---|---|---|
| Независимость от локального хука | Нет | Частично | Да, на PR/main |
| Проверка уже закоммиченного секрета | Только отдельный скан | --staged не проверит файлы | gitleaks dir проверит snapshot |
| Типы и формат | Вручную | Нет в хуках практики №4 | Ruff и mypy отдельными шагами |
| Диагностика | Только локальный вывод | Все проверки в одном статусе | Отдельные lint/secrets и логи шагов |
| Обязательные статусы | Нет | Одно имя на разные проверки | lint и secrets по требованиям курса |
| Поддержка | Инструкции могут разойтись | Настройка хуков не заменяет стадии | Единый lock, расширение jobs на практике №6 |

Выбран C. В текущей практике включены только lint/secrets; остальные стадии — план.

## Решение

1. Схема пайплайна:

| Job | Что запускает | Триггер | needs | Обязательность и время |
|---|---|---|---|---|
| lint | uv sync --locked; Ruff check; Ruff format --check; mypy | PR → main, push main | Нет | Required; [прогон 1](https://github.com/Veissez/booknest-api/actions/runs/48881140924) — 10 с, [прогон 2](https://github.com/Veissez/booknest-api/actions/runs/48886819058) — 16 с |
| secrets | gitleaks 8.28.0 dir из образа | PR → main, push main | Нет | Required; [прогон 1](https://github.com/Veissez/booknest-api/actions/runs/48881140924) — 5 с, [прогон 2](https://github.com/Veissez/booknest-api/actions/runs/48886819058) — 8 с |
| test | pytest + PostgreSQL | Не активирован | План lint | Практика №6, не измерено |
| build | docker build | Не активирован | План lint/secrets/test | Практика №6, не измерено |
| publish | GHCR | Не активирован; план push main | План build | Не required, практика №6 |

2. Ветки соответствуют GitHub Flow: main в обоих событиях. Python 3.12 берётся из
   .python-version; setup-uv устанавливает uv 0.13.13. Версии инструментов — из lock.
   GITHUB_TOKEN имеет только contents:read; оба активных job с timeout 10 минут.
3. С 2026-12-12 активен [protect-main](https://github.com/Veissez/booknest-api/rules/29328633) только для `refs/heads/main`:
   запрет удаления/force push, изменения через PR, обязательное разрешение обсуждений,
   обязательные `lint` и `secrets` от GitHub Actions (integration_id=15368).
   Bypass пуст, `current_user_can_bypass=never`, up-to-date выключен.
   Required approvals=0; внешнее approval qorvexel без write проверяет владелец вручную.
   Состояние проверено автором через API; в PR оба job имеют Required
   ([фиксация](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7636612190)). Настройки в этой правке документации
   не меняются. Отрицательная проба UI blocked merge теперь [выполнена отдельно](https://github.com/Veissez/booknest-api/pull/4#issuecomment-7641393660).
4. CI проверяет текущие файлы ветки с gitleaks dir, без полной истории.
   Причина: быстрый feedback на текущий PR; полная история отдельно проверяется
   gitleaks git локально (практика №4). Этот выбор не выдаёт скан snapshot за историю.
5. В pre-commit остаются пять базовых хуков и системный gitleaks --staged.
   Сканирование секретов намеренно повторяется: локальный быстрый отказ и CI для
   клона без хука. Линтеры не добавляются в pre-commit в этой практике.
6. План практики №6: ghcr.io/veissez/booknest-api с тегом SHA коммита, вход через
   GITHUB_TOKEN только в publish на push main. Публикация сейчас отсутствует;
   кэш uv не является опубликованным образом.

## Обоснование решения

Параллельные lint и secrets независимо сообщают причину отказа. --locked исключает
скрытую смену зависимостей между разработчиком и CI. Настоящая блокировка merge
требует настроек GitHub, одного YAML недостаточно.

## Последствия

Официальный шаблон адаптирован к uv, GitHub Flow и сканированию текущих файлов.
Закомментированные test/build/publish сохранены для следующей практики.
Историческое предсказание до первого прогона сохранено в
[отчёте проверок](../practices-3-5-verification.md#предсказание-до-первого-ci-прогона).
Факт: [первый прогон](https://github.com/Veissez/booknest-api/actions/runs/48881140924) на `63bb23f` сразу зелёный — lint 10 с,
secrets 5 с; предсказание совпало. [Второй прогон](https://github.com/Veissez/booknest-api/actions/runs/48886819058) на `95e0139f`
также зелёный — lint 16 с, secrets 8 с. Это времена job, не отдельных команд.
Автор прочитал результаты GitHub Actions; это не локальные Docker-проверки.
Временный ci_negative_probe.py намеренно вызвал Ruff F401 в отдельном PR №4:
[lint failure / secrets success](https://github.com/Veissez/booknest-api/actions/runs/48913624762).
На head b52e79771fe49d1b5df65ccb183f8a250427de68 Required lint блокировал кнопку
merge для владельца ([наблюдение](https://github.com/Veissez/booknest-api/pull/4#issuecomment-7641393660)); merge/bypass не выполнялись.
Это тестовый дефект, не найденная неисправность приложения. Полные новые измерения
пяти локальных команд и контейнерного runner — в [отчёте](../practices-3-5-verification.md).
Сравнение экономии времени без равных условий не заявляется.

### Риски и митигация

| Риск | Вероятность / влияние | Действие |
|---|---|---|
| Ошибка применения обязательных статусов | Конфигурация и отрицательная UI-проба проверены / высокое | Required lint дал F401, merge disabled; REST merge не вызывался |
| Новый секрет добавлен мимо хука | Средняя / высокое | CI gitleaks dir по snapshot |
| Старый секрет скрыт удалением файла | Средняя / высокое | Отдельный скан истории, отзыв найденного секрета |
| Внешний action изменён | Средняя / высокое | Сейчас версии курса; закрепление action SHA — отдельное усиление |

## Связь с другими ADR

[001](001-branching-strategy.md) — процесс PR;
[002](002-dependency-manager.md) — lock;
[003](003-configuration.md) — секреты и pre-commit.

## Источники

- Методичка №5 из архива, шаги 1–6, ситуация C.
- [Официальный шаблон workflow](https://github.com/andrey-limasov/app-conf/blob/main/workshops/workshop5/github-actions-template.yml), получен отдельно 2026-12-12.
- [Материалы воркшопа №5](https://github.com/andrey-limasov/app-conf/blob/main/workshops/workshop5/workshop5-materials.md), получены отдельно.
- [Шаблон ADR](https://github.com/andrey-limasov/app-conf/blob/main/workshops/workshop2/adr-template.md).

## История изменений

| Дата | Статус | Изменение | Автор |
|---|---|---|---|
| 2026-12-12 | Предложено | Первоначальная версия: lint/secrets и регламент; защита тогда ожидалась | Veissez |
| 2026-12-12 | Предложено | Зафиксированы активный protect-main, зелёные прогоны и внешние результаты; отрицательная проба остаётся открытой | Veissez |

## Приложение А. Проверки и место запуска

Источник всех 13 ручных замеров ниже — [issue №5](https://github.com/Veissez/booknest-api/issues/5),
2026-12-12, BookNest `96de0ca281d738839c5b2ddbb19497daed91e057`.
Исполнитель — Veissez; это собственные проверки автора, не проверки qorvexel.
Время — единичное wall-clock измерение `time.monotonic()` вокруг `subprocess`;
все измеренные команды завершились с exit 0. Новых замеров для этой правки не было.

Первые пять команд выполнены в Linux-среде автора вне Actions: Python 3.12.16,
uv 0.13.13, gitleaks 8.28.0. Для них нет job; фактический триггер — ручной запуск.

| Проверка | Команда | Место запуска | Job | Триггер | Фактически измеренное время и условия |
|---|---|---|---|---|---|
| Ruff | `uv run ruff check .` | Linux-среда Veissez | — | Вручную | 4.981485 с; включены первая установка окружения и загрузки |
| Формат | `uv run ruff format --check .` | Linux-среда Veissez | — | Вручную | 0.073601 с; 11 файлов |
| Типы | `uv run mypy .` | Linux-среда Veissez | — | Вручную | 2.109674 с; 2 исходных файла |
| Все хуки, включая staged-сканер | `uv tool run --from pre-commit==4.5.1 pre-commit run --all-files` | Linux-среда Veissez | — | Вручную; штатный установленный хук срабатывает при commit | 31.048940 с; 6 Passed, включена установка окружений; это не замер отдельного gitleaks и не скан истории |
| История | `gitleaks git . --redact --no-banner --no-color -v` | Linux-среда Veissez, полный клон | — | Вручную | 0.412534 с; 17 коммитов, no leaks found |

Следующие восемь команд запускал подготовленный Veissez временный
[workflow acceptance-probe.yml](https://github.com/Veissez/booknest-api/blob/b52e79771fe49d1b5df65ccb183f8a250427de68/.github/workflows/acceptance-probe.yml)
на GitHub-hosted Ubuntu runner: Docker 29.4.2, Compose v5.1.3,
проект `booknest-accept-${GITHUB_RUN_ID}`, APP_PORT=18003, APP_ENV=dev.
Общий источник — [run 48913624776, job acceptance / 150434989088](https://github.com/Veissez/booknest-api/actions/runs/48913624776/job/150434989088).
Фактическое событие — `pull_request` в main в отдельном тестовом PR №4.
HEAD самого тестового PR — `b52e79771fe49d1b5df65ccb183f8a250427de68`;
явный checkout проверяемого приложения — `96de0ca281d738839c5b2ddbb19497daed91e057`.
Этот временный job не является постоянным build/test в основном CI.

| Проверка | Команда | Место запуска | Job | Триггер | Фактически измеренное время и условия |
|---|---|---|---|---|---|
| Конфигурация Compose | `docker compose config --quiet` | Ubuntu runner, каталог target | acceptance | pull_request → main, тестовый PR №4 | 0.129476 с; до сборки |
| Runtime-образ без кэша слоёв | `docker compose build --no-cache --progress plain` | Тот же runner | acceptance | То же событие PR №4 | 9.334272 с; PostgreSQL скачан до замера, Python/uv внутри build включены |
| Сравнительный baseline | `docker build --no-cache -f docs/Dockerfile.baseline -t booknest-accept:baseline .` | Тот же runner | acceptance | То же событие PR №4 | 4.209568 с; после runtime, общий base уже скачан; не пара для вывода об ускорении |
| Чистый старт стека | `docker compose up --no-build -d --wait --wait-timeout 180` | Тот же runner, отдельный Compose-проект | acceptance | То же событие PR №4 | 11.406232 с; после настоящего down -v и проверки отсутствия старого тома |
| HTTP /health с реальной БД | `curl --fail-with-body -sS http://localhost:18003/health` | Тот же runner → тестовый стек | acceptance | То же событие PR №4 | 0.041766 с; HTTP 200, настоящая БД |
| HTTP /version | `curl --fail-with-body -sS http://localhost:18003/version` | Тот же runner → тестовый стек | acceptance | То же событие PR №4 | 0.006587 с; 0.2.0 / BookNest |
| Инвентаризация runtime | `docker compose exec -T app python -c …` (полный код ниже и в workflow) | Тот же runner → контейнер app | acceptance | То же событие PR №4 | 0.165105 с; нет .env/.git/локального venv/uv, штатный /app/.venv сохранён |
| Кэш после изменения кода | `docker compose build --progress plain` после временного комментария в main.py | Тот же runner | acceptance | То же событие PR №4 | 0.481752 с; uv sync CACHED, COPY кода выполнен заново, затем main.py восстановлен |

Полная измеренная команда инвентаризации, без значений секретов:

```bash
docker compose exec -T app python -c 'from pathlib import Path; import shutil; forbidden=["/app/.env","/app/.git","/app/venv","/app/env","/app/.venv/LOCAL_VENV_PROBE"]; print("app entries:",sorted(p.name for p in Path("/app").iterdir())); print("forbidden:",{p:Path(p).exists() for p in forbidden}); print("intentional dependency venv:",Path("/app/.venv/pyvenv.cfg").read_text()); print("uv:",shutil.which("uv")); assert not any(Path(p).exists() for p in forbidden); assert Path("/app/.venv/bin/python").exists(); assert shutil.which("uv") is None'
```

Контейнеры, сеть, том и тестовые теги после прогона удалены; итоговые списки
ресурсов по label проекта пусты. Обёртка измерения, подготовка маркеров и очистка
сохранены в указанном workflow и логе. Времена относятся к исходному 96de0ca;
они не переносятся на более поздние SHA как новые измерения.

Постоянный CI и будущие стадии учитываются отдельно:

| Проверка / стадия | Команда | Место запуска | Job | Триггер | Время / статус |
|---|---|---|---|---|---|
| Линтинг, формат, типы | `uv sync --locked`; `uv run ruff check .`; `uv run ruff format --check .`; `uv run mypy .` | GitHub-hosted Ubuntu runner | lint | pull_request → main; push main | [CI исходного 96de0ca](https://github.com/Veissez/booknest-api/actions/runs/48911305086): весь job 10 с; это не времена отдельных шагов |
| Секреты текущих файлов | `docker run --rm -v "$GITHUB_WORKSPACE:/repo:ro" -w /repo zricethezav/gitleaks:v8.28.0 dir . --redact --no-banner --no-color -v` | GitHub-hosted Ubuntu runner | secrets | pull_request → main; push main | Тот же CI: весь job 12 с; snapshot, не история |
| Тесты с PostgreSQL | План: `uv run pytest` | План: CI с PostgreSQL | План: test после lint | План: PR → main; push main | План, не измерено; стадия выключена, практика №6 |
| Сборка | План: `docker build -t app:${{ github.sha }} .` | План: CI | План: build после lint/secrets/test | План: PR → main; push main | План, не измерено; стадия выключена; ручные 9.334272 с ей не приписываются |
| Публикация | План: вход в GHCR и `docker/build-push-action` с SHA-тегом | План: CI → GHCR | План: publish после build | План: только push main после merge | План, не измерено; стадия выключена, практика №6 |

CI и ручные команды имеют разный состав и стартовое состояние; общая экономия
времени не вычисляется. Прогнозы до первого CI и исходные времена job из раздела
«Последствия» сохранены как исторические. Windows-измерения Арсения на 95e0139f
остаются его отдельными результатами из приложения В и не заменяются этими таблицами.

## Приложение Б. Разметка официального шаблона

| Блок | Адаптация |
|---|---|
| on | pull_request и push → main |
| lint | uv, .python-version; Poetry удалён, uv закреплён 0.13.13 |
| secrets | gitleaks files сохранён, history/detect-secrets удалены |
| test/build/publish | Остались комментариями до практики №6 |
| permissions | contents:read, дополнительных прав нет |

## Приложение В. Ревью другой команды

Получены [контейнерный отчёт](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638844291), [размеры и кэш](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7638991947),
[хуки и история](https://github.com/Veissez/booknest-api/pull/3#issuecomment-7639152444) от Арсения (qorvexel) на `95e0139f`.
Он подтвердил шесть хуков и отдельный скан 11 коммитов без находок, блокировку
фиктивного коммита gitleaks и очистку пробы. Это внешние проверки на его компьютере,
не запуск автора и не ревью workflow по всем пунктам. Блокировку merge при красном CI
он явно не проверял. Общую приёмку эти комментарии не закрывают.

## Приложение Г. Ответы на ревью

Автор перенёс внешние результаты со ссылками; по проверенным хукам замечаний нет.
Оценки чек-листа workflow за qorvexel не выставлялись. Для завершения остаётся
повторное внешнее ревью актуальной документации и общая приёмка.
Отрицательная проба CI выполнена автором отдельно; внешние результаты и их SHA сохранены.
