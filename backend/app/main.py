from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .routers import auth, dashboard, events, registrations


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="GuildOps",
    description="Event operations for tech communities: capacity-safe RSVP, "
                "waitlist promotion, QR check-in and KPI reporting.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(registrations.router)
app.include_router(dashboard.router)

_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "service": "guildops"}


if _FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=_FRONTEND_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(_FRONTEND_DIR / "index.html")
