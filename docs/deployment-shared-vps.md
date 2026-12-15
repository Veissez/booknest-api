# BookNest на общем VPS: порядок подготовки и проверок

## Границы

Это инструкция и план, не журнал выполненного деплоя. ADR 006 — «Предложено».
Целевой BookNest: https://booknest.48-102-160-127.sslip.io.
Существующий PCPulse: https://48-102-160-127.sslip.io; его доступность сохраняется.
Исполнитель серверных команд — Veissez. Внешнее ревью/приёмка qorvexel ещё ожидаются.
Не переносить результаты PCPulse, qorvexel или n1ftyz на BookNest.

Текущее состояние и выполненные проверки — [ADR 006](adr/006-production-environment.md).
GitHub: draft [№12](https://github.com/Veissez/booknest-api/pull/12), открытая основа
[№3](https://github.com/Veissez/booknest-api/pull/3). Автоматического merge/закрытия нет.

## До серверных изменений

1. Получить актуальное ревью кода/ADR и согласовать входной пробел Alembic/миграций.
2. Решить порядок интеграции №3 и №12; сохранить актуальные проверки и авторство.
3. После разрешённого merge дождаться publish полного SHA main и проверить публичный pull.
   CI PR не публикует образ; тег рабочей ветки не является серверным релизом.
4. На VPS не собирать приложение. Иметь Python 3, curl, Docker Compose, flock.
5. Снять состояние контейнеров, Caddyfile, сетей, доступность PCPulse. Сохранить резервную
   копию Caddyfile вне клона и её точный путь. До проверки не заменять/не перезагружать конфигурацию.
6. Не выводить deploy/.env, DATABASE_URL, токены или полный compose config.
   Не выполнять down для PCPulse, не удалять его тома и не перезагружать VPS для установки BookNest.

## Отдельное имя и секретный env

Проверить DNS имени BookNest с VPS и внешнего клиента. Ответ DNS не подтверждает HTTP/TLS.
В /home/pcpulse/booknest создать deploy/.env из deploy/.env.example с umask 077 и chmod 600.
Задать APP_IMAGE=ghcr.io/veissez/booknest-api, PUBLIC_URL с HTTPS и LOG_LEVEL=INFO.
POSTGRES_PASSWORD — новый случайный hex-пароль, не пароль PCPulse.
APP_TAG при первом запуске — существующий опубликованный полный SHA main;
до успешной проверки это кандидат, а не доказанная рабочая версия.
Значения не коммитить. Env должен быть совместим с shell, поскольку deploy.sh его читает.
Проверить stat -c %a deploy/.env и Compose config --quiet, без вывода секретов.

## Единственный Caddy и сеть

В продовом Compose имя сервиса — booknest-app, не app.
Это предотвращает конфликт с именем app PCPulse в DNS сетей, доступных общему Caddy.
Корневой Compose разработки остаётся отдельным.

План подключения после подтверждения образа и резервной копии:
- создать booknest-edge с меткой назначения BookNest;
- подключить работающий pcpulse-prod-proxy-1 к ней с alias booknest-proxy;
- проверить, что прежняя сеть/IP PCPulse сохранились и PCPulse отвечает;
- BookNest входит в edge под уникальным booknest-app; его db остаётся только в собственной default-сети.

Команды для этого этапа (не запускать до проверки фактического состояния):
```bash
docker network create --label booknest.purpose=production-edge booknest-edge
docker network connect --alias booknest-proxy booknest-edge pcpulse-prod-proxy-1
```

Не повторять create/connect вслепую: сначала inspect существующей сети/контейнера.
Подключение сети изменяет работающий прокси; сразу проверить PCPulse и остановиться при отклонении.

В /home/pcpulse/pcpulse/deploy/Caddyfile сохранить существующий site block PCPulse
и добавить второй, только для BookNest:
```caddyfile
booknest.48-102-160-127.sslip.io {
    reverse_proxy booknest-app:8000
}
```

Не менять DOMAIN PCPulse. Второй proxy и повторные host mappings 80/443 не создаются.
До reload проверить совпадение host-файла и смонтированного /etc/caddy/Caddyfile:
при атомарной замене bind-mounted файла контейнер может видеть прежний inode.
Сравнить SHA256 файлов; при несовпадении остановиться, а не объявлять валидацию новой конфигурации.

```bash
docker exec pcpulse-prod-proxy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
docker exec pcpulse-prod-proxy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

Reload выполнять только после успешной валидации. Затем проверить оба публичных адреса.
До запуска BookNest его маршрут может отвечать 502 — это не готовность и не ошибка PCPulse.
Если конфигурация не прошла проверку, её не загружать.
Для возврата: восстановить резервное содержимое в существующий host-файл, проверить совпадение,
validate и reload, затем health PCPulse. Не выполнять down/recreate Caddy для обычного reload.

Сеть, подключённая через docker network connect, сохраняется при restart, но не при удалении контейнера.
Перед обслуживанием/пересозданием Caddy согласовать действия с qorvexel;
повторно подключить edge и alias, при смене IP перезапустить BookNest и проверить оба сервиса.
Автоматизация этого в постоянной конфигурации PCPulse требует отдельной согласованной правки.

## Запуск опубликованного образа

Из /home/pcpulse/booknest:
```bash
sh deploy/deploy.sh sha-<полный-SHA-main>
docker compose --env-file deploy/.env -f deploy/compose.yaml ps
```

Реальная команда подставляет существующий тег, не текст в угловых скобках.
При первом старте без прежнего рабочего контейнера возврат к предыдущей версии не гарантируется.
deploy/start_app.py должен разрешить booknest-proxy; DNS failure останавливает запуск.
Он доверяет только одному точному IPv4. После смены IP прокси нужен restart BookNest.
Не включать wildcard как способ обойти ошибку.

Скрипт проверяет образ/ID/health, team=BookNest и связь публичного Request ID с логом
ожидаемого контейнера. LOG_LEVEL=INFO нужен для события request finished.
Одного ответа 200 недостаточно. Полный SHA контейнера дополнительно фиксируется через inspect;
версия 0.2.0 в /version не доказывает SHA.
Проверить exit и строку Verified; при ошибке не считать поставку успешной.
APP_TAG обновляется только после проверки, через .env.next с правами 600.

## Обновление, отказ и откат

Перед попыткой сохранить полный подтверждённый тег вне клона и метку времени.
Файл с произвольным тегом не считается доказательством работы.
Обычный обновляющий запуск использует ту же команду с новым опубликованным SHA.
Откат — с прежним проверенным SHA; после него снова inspect/public health/Request ID.
Не использовать latest и не восстанавливать прошлые времена предположениями.

Если preflight не совпадает с текущим контейнером после прерванного запуска,
не подменять env ради зелёного результата. Отдельно восстановить через Compose подтверждённый тег,
проверить check_deployment.py, только затем привести запись APP_TAG к факту.
Аварийный ручной путь и автоматический rollback ещё нужно отрепетировать в контролируемом сценарии.
Не выполнять разрушительные миграции: миграций BookNest пока нет; это отдельный незавершённый вход.

Замеры:
- время команды pull отдельно, up/проверки отдельно, всего deploy.sh отдельно;
- merge→публичная версия отдельно от времени скрипта;
- при обновлении/откате параллельно опрашивать health, фиксировать UTC-время и HTTP-код;
- отличать интервал между наблюдениями и точный непрерывный простой.
Пока эти значения — план, не измерено.

## Серверные проверки и доказательства

Для краткости ниже dc означает:
docker compose --env-file deploy/.env -f deploy/compose.yaml.

| Проверка | Как подтвердить | Пока |
|---|---|---|
| Образ/права/состав | inspect image/ID, user appuser, отсутствие .env/.git/локального venv/uv; штатный .venv допустим | Не выполнено на новом образе |
| Публичный HTTP/TLS | HTTP→HTTPS; health 200/database ok без -k, issuer/срок/имя | Не выполнено |
| Prod-документация | docs/redoc/openapi.json → 404; снимок и dev отдельно | Публично не выполнено |
| Forwarded | HTTPS redirect через Caddy; поддельные заголовки от недоверенного peer не меняют доверенную схему; сквозной client IP | Не выполнено |
| Request ID | Уникальный accept-booknest-... в ответе и серверном JSON с тем же временем/path/status | Не выполнено публично |
| БД | Контролируемый stop/start только db BookNest: 200→503→200 без restart app; PCPulse остаётся доступен | Не выполнено |
| Restart | Завершить PID1 только booknest-app; RestartCount растёт, health восстановлен | Не выполнено |
| Постоянный файл | Создать запись с ID; сохранить старый ID контейнера; recreate только booknest-app; новый ID и прежняя запись в app_logs | Не выполнено контейнерно |
| Ротация | Зафиксировать порог/резервные файлы и чтение после ротации; unit-порог 256 байт не выдавать за реальный 10-МиБ прогон | Только unit-тест |
| Изоляция портов | Нет host ports у BookNest app/db; внешний TCP 8000/5432, дополнительная мобильная сеть при доступном HTTPS | Не выполнено |
| Откат/очистка | Старый проверенный SHA, замеры, фактическое восстановление; удалить только собственные тестовые ресурсы | Не выполнено |

Просмотр и поиск:
```bash
docker compose --env-file deploy/.env -f deploy/compose.yaml logs --no-log-prefix --tail 100 booknest-app
docker compose --env-file deploy/.env -f deploy/compose.yaml exec -T booknest-app sh -c 'grep -H -F -- "$1" /var/log/booknest/app.jsonl*' sh <request_id>
```

Том app_logs переживает пересоздание контейнера, пока не удалён.
Ротация и down -v могут уничтожить записи. Отдельное резервное копирование пока не реализовано.
Инструкция описывает ожидаемое поведение; факт сохранности требует старого/нового container ID и найденной записи.

## Передача внешнего ревью и приёмке

В PR указать фактический HEAD, ссылки на зелёный CI и отдельные собственные проверки Veissez.
Передать qorvexel код/ADR/схему/карту DoD и ограничения. Новые коммиты требуют повторного ревью.
Не менять статусы ADR и не выдавать Approve от другого пользователя.
Приёмка публичного URL — отдельный результат с командами, временем, сетями и серверной строкой.
Результаты qorvexel/n1ftyz подписываются их username, а не объявляются непосредственными действиями Veissez.

## Очистка и сохранение фактов

Временная БД тестов помечена booknest.purpose=integration-test и опубликована только на loopback.
Перед удалением сверить имя/метку/тома; удалить только этот контейнер и его собственные тестовые данные.
Не применять общий docker prune и не удалять чужие/производственные тома.
Сохранить логи, SHA, команды и время до очистки. Удаление пока не объявлено выполненным.
## Уточнение после предварительного ревью: минимальная приёмка 8.1–8.2
[Ревью qorvexel](https://github.com/Veissez/booknest-api/pull/12#issuecomment-7737431516) относится к 4c3a960 и является документальным Comment, не Approve и не публичной приёмкой. Этот раздел уточняет объём текущей подготовки: миграции и полные практики №3–6 не добавляются. Отсутствие Alembic/миграций сохраняется как ограничение BookNest относительно №6 и не блокирует три внешние проверки шага 8.1. Расширенные restart/отказ БД/recreate/замеры из таблицы выше остаются планом полной практики, а не условием встречной приёмки PCPulse.
### Порядок интеграции — предложен, merge пока запрещён
1. PR №3: текущий HEAD 59aa762d2698426d45c8bc8398ba6918eccccf88; Approve qorvexel относится именно к нему, CI 48964696774: lint/secrets success. Новые правки в эту основу ради №7 не добавлять. Описание PR со старым d93d156 не является указанием текущего HEAD.
2. После отдельного решения владельца интегрировать №3 через Create a merge commit; дождаться push-CI main. Одобрение №3 не переносить на №12. Сейчас этот шаг не выполняется.
3. После этого обновить deploy/shared-vps из main обычным merge без переписывания истории; проверить оставшийся diff №12 и заново lint/secrets/test/build. Получить новое внешнее ревью итогового SHA. Draft и статус ADR менять отдельно.
4. После отдельно разрешённой интеграции №12 дождаться publish полного SHA main и проверить pull из GHCR. Текущий PR-CI образ не публикует. До публикации минимальный запуск не объявляется готовым; ради него не обходить проверки и не сливать PR преждевременно.
### Состояние и резервная копия до подключения Caddy (SSH)
Команды выполнять по одной; при ошибке остановиться. Сначала подтвердить ожидаемые контейнеры, старую сеть/IP и успешный health PCPulse. Ниже переменные относятся к текущей SSH-сессии; после переподключения восстановить их из записанного точного пути. Секреты не выводятся.
```bash
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
curl --fail --silent --show-error --connect-timeout 5 --max-time 15 https://48-102-160-127.sslip.io/health
docker inspect pcpulse-prod-proxy-1 --format '{{json .NetworkSettings.Networks}}'
CADDY_FILE=/home/pcpulse/pcpulse/deploy/Caddyfile; CADDY_BACKUP="$HOME/pcpulse-Caddyfile.before-booknest-$(date -u +%Y%m%dT%H%M%SZ)"; cp -p "$CADDY_FILE" "$CADDY_BACKUP" && cmp "$CADDY_FILE" "$CADDY_BACKUP" && printf 'Backup: %s\n' "$CADDY_BACKUP"
sha256sum "$CADDY_FILE" "$CADDY_BACKUP"; docker exec pcpulse-prod-proxy-1 sha256sum /etc/caddy/Caddyfile
```

Все хеши должны совпасть. После connect немедленно повторить health PCPulse и inspect сетей. При изменении исходной сети/IP или отказе PCPulse остановиться. Содержимое Caddyfile менять в существующем inode, сохранив блок PCPulse. Сравнить хеш host/container, затем validate и reload.

### Аварийный возврат Caddy (SSH)

После переподключения установить CADDY_BACKUP в точный записанный путь. Не выбирать копию по догадке. Команды выполнять по одной, при ошибке остановиться.

```bash
test -s "$CADDY_BACKUP" && cat "$CADDY_BACKUP" > /home/pcpulse/pcpulse/deploy/Caddyfile
sha256sum "$CADDY_BACKUP" /home/pcpulse/pcpulse/deploy/Caddyfile; docker exec pcpulse-prod-proxy-1 sha256sum /etc/caddy/Caddyfile
docker exec pcpulse-prod-proxy-1 caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile && docker exec pcpulse-prod-proxy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
curl --fail --silent --show-error --connect-timeout 5 --max-time 15 https://48-102-160-127.sslip.io/health
```

Перед третьей командой вручную проверить совпадение всех хешей; иначе reload запрещён. После возврата PCPulse проверяется первым. BookNest после удаления его site block ожидаемо недоступен: это откат подключения, не приёмка двух сервисов. Добавленную edge-сеть можно оставить до разбора; исходную сеть PCPulse не отключать. Down/recreate PCPulse не выполнять. Ручное подключение edge теряется при recreate прокси. Постоянное подключение в Compose PCPulse — отдельная согласованная правка. После recreate проверить сеть, при необходимости повторить connect с alias booknest-proxy; при смене IP перезапустить только booknest-app и проверить оба сервиса.

### Аварийный возврат BookNest при неисправной текущей версии (SSH)

deploy.sh здесь не использовать: его preflight требует исправную текущую версию. Нужен заранее сохранённый ВНЕ клона файл $HOME/booknest-last-verified-tag с одним ранее проверенным sha- и 40 hex-символами. Запись создавать только после успешного check_deployment.py. При первом запуске проверенного предшественника ещё нет. Команды сохраняют тома и БД; восстановления данных они не обещают. Из /home/pcpulse/booknest, по одной команде; при любой ошибке lock/тега/pull/up/верификатора остановиться:

```bash
exec 9>deploy/.deploy.lock; flock -n 9
RECOVERY_TAG=$(cat "$HOME/booknest-last-verified-tag"); printf '%s\n' "$RECOVERY_TAG" | grep -Eq '^sha-[0-9a-f]{40}$'
APP_TAG="$RECOVERY_TAG" docker compose --env-file deploy/.env -f deploy/compose.yaml pull booknest-app && APP_TAG="$RECOVERY_TAG" docker compose --env-file deploy/.env -f deploy/compose.yaml up -d --wait --wait-timeout 180 booknest-app
python3 deploy/check_deployment.py "$(APP_TAG="$RECOVERY_TAG" docker compose --env-file deploy/.env -f deploy/compose.yaml ps -q booknest-app)" "ghcr.io/veissez/booknest-api:$RECOVERY_TAG" https://booknest.48-102-160-127.sslip.io
```

Сначала восстановить сеть/маршрут Caddy, если причина в них. Верификатор сверяет тег, image ID, container health, публичные health/team и JSON-лог ожидаемого контейнера. Только после строки Verified и exit 0 привести APP_TAG к факту и проверить PCPulse:

```bash
test "$(grep -c '^APP_TAG=' deploy/.env)" -eq 1 && (umask 077; sed "s/^APP_TAG=.*/APP_TAG=$RECOVERY_TAG/" deploy/.env > deploy/.env.next) && mv deploy/.env.next deploy/.env
curl --fail --silent --show-error --connect-timeout 5 --max-time 15 https://48-102-160-127.sslip.io/health
flock -u 9; exec 9>&-
```

После любого впервые подтверждённого успешного запуска сохранить проверенный тег вне клона (RECOVERY_TAG ниже должен быть фактически проверенным тегом):

```bash
(umask 077; printf '%s\n' "$RECOVERY_TAG" > "$HOME/booknest-last-verified-tag.next") && mv "$HOME/booknest-last-verified-tag.next" "$HOME/booknest-last-verified-tag"
```

### Проверка обоих сервисов после connect/reload и готового BookNest

SSH, без -k. Сначала PCPulse. До запуска BookNest его 502 не считать приёмкой:

```bash
curl --fail --silent --show-error --connect-timeout 5 --max-time 15 https://48-102-160-127.sslip.io/health && curl --fail --silent --show-error --connect-timeout 5 --max-time 15 https://48-102-160-127.sslip.io/version
curl --silent --show-error --max-time 15 --dump-header - --output /dev/null http://booknest.48-102-160-127.sslip.io/health
curl --fail --silent --show-error --max-time 15 --dump-header - -H 'X-Request-ID: accept-pcpulse-1' https://booknest.48-102-160-127.sslip.io/health
curl --silent --show-error --max-time 15 --output /dev/null --write-out 'docs HTTP=%{http_code}\n' https://booknest.48-102-160-127.sslip.io/docs
docker compose --env-file deploy/.env -f deploy/compose.yaml logs --no-log-prefix --since 5m booknest-app | grep -F 'accept-pcpulse-1'
```

Ожидания: PCPulse health=200/database ok, version team=PCPulse; HTTP BookNest 308 (или корректный 3xx) с Location на тот же HTTPS-host/path; HTTPS health=200/database ok и X-Request-ID: accept-pcpulse-1; docs=404. Серверный JSON: request_id=accept-pcpulse-1, path=/health, status=200, event=request finished. Не подменять его выводом клиента. Дополнительно BookNest /version должен содержать team=BookNest. Зафиксировать UTC-время, SHA, image digest и container ID.

SSH: проверить отсутствие публикаций у обоих стеков app/db и отдельные тома/сети BookNest:

```bash
docker ps --format 'table {{.Names}}\t{{.Ports}}'
docker compose --env-file deploy/.env -f deploy/compose.yaml ps -q | xargs -r docker inspect --format '{{.Name}} ports={{json .HostConfig.PortBindings}} mounts={{range .Mounts}}{{.Name}}:{{.Destination}} {{end}} networks={{json .NetworkSettings.Networks}}'
```

У BookNest booknest-app/db нет HostPort; БД только в booknest-prod_default, app также в booknest-edge; тома booknest-prod_pgdata и booknest-prod_app_logs отделены от PCPulse. Временная тестовая БД с loopback-портом не является prod-БД. Внешний компьютер, PowerShell:

```powershell
Test-NetConnection 48.102.160.127 -Port 8000 -InformationLevel Quiet
Test-NetConnection 48.102.160.127 -Port 5432 -InformationLevel Quiet
```

Оба False при доступном HTTPS. qorvexel оформляет собственные три проверки шага 8.1 отдельным Comment без Approve; затем фиксируется встречная приёмка по 8.2. Собственные запросы Veissez её не заменяют. Команды дополнения пока план, не журнал выполненного серверного запуска.
