from fastapi import FastAPI

app = FastAPI(title="BookNest", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    """Проверка доступности API."""
    return {"status": "ok"}
