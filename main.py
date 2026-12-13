import logging

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from settings import settings

app = FastAPI(
    title="BookNest",
    version="0.2.0",
    docs_url="/docs" if settings.app_env == "dev" else None,
    redoc_url="/redoc" if settings.app_env == "dev" else None,
    openapi_url="/openapi.json" if settings.app_env == "dev" else None,
)
TEAM_NAME = "BookNest"
logger = logging.getLogger("uvicorn.error")


@app.get("/")
async def root() -> dict[str, str]:
    """Стартовый эндпоинт учебного приложения из методички №3."""
    return {"message": "Hello World"}


@app.get("/health")
def health() -> JSONResponse:
    """Проверяет доступность PostgreSQL, не раскрывая строку подключения."""
    try:
        with psycopg.connect(
            settings.database_url, connect_timeout=settings.db_connect_timeout
        ) as connection:
            connection.execute("SELECT 1")
    except psycopg.Error as exc:
        # Сообщение драйвера может содержать адрес/пользователя; пишем только тип.
        logger.warning("Health check: database unavailable (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "database": "unavailable"},
        )
    return JSONResponse(content={"status": "healthy", "database": "ok"})


@app.get("/version")
async def version() -> dict[str, str]:
    """Версия приложения и команда-владелец."""
    return {"version": app.version, "team": TEAM_NAME}


@app.get("/books/statuses")
def book_statuses() -> dict[str, int]:
    """Educational stage-9 query requiring a matching migration."""
    with psycopg.connect(
        settings.database_url, connect_timeout=settings.db_connect_timeout
    ) as connection:
        rows = connection.execute(
            "SELECT status, count(*) FROM books GROUP BY status"
        ).fetchall()
    return {status: count for status, count in rows}
