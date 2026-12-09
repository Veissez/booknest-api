# BookNest

Учебный API для ведения списка книг: название, автор и статус чтения.

Сейчас доступна минимальная заготовка FastAPI версии `0.2.0`:

| Метод и путь | Ответ | Назначение |
|---|---|---|
| `GET /health` | `{"status":"ok"}` | Проверка доступности API |
| `GET /version` | `{"version":"0.2.0","team":"BookNest"}` | Версия приложения и команда-владелец |
| `GET /docs` | Swagger UI | Автоматическая документация |
| `GET /openapi.json` | OpenAPI JSON | Схема API |

Добавление, просмотр, изменение и удаление книг пока не реализованы.

## Установка и запуск

Нужен Python 3.10 или новее. Команды выполняются из каталога проекта.

```bash
git clone https://github.com/Veissez/booknest-api.git
cd booknest-api
```

Linux / macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --reload
```

Windows / PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Сервер доступен по адресу http://127.0.0.1:8000. Документация: http://127.0.0.1:8000/docs.

Проверка в другом терминале:

```bash
curl -i http://127.0.0.1:8000/health
curl -i http://127.0.0.1:8000/version
```

В Windows / PowerShell используйте `curl.exe` вместо `curl`.
Для `/health` ожидается HTTP `200` и JSON `{"status":"ok"}`.
Для `/version` ожидается HTTP `200` и JSON `{"version":"0.2.0","team":"BookNest"}`.
Версия берётся из `app.version`. Остановка сервера — `Ctrl+C`.
