from fastapi import FastAPI

app = FastAPI(title="BookNest", version="0.2.0")
TEAM_NAME = "BookNest"


@app.get("/health")
async def health() -> dict[str, str]:
    """Проверка доступности API."""
    return {"status": "ok"}


@app.get("/version")
async def version():
    """Версия приложения и команда-владелец."""
    return {"version": app.version, "team": TEAM_NAME}
