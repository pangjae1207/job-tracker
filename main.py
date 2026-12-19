import asyncio
import sys
from contextlib import asynccontextmanager

# Windows에서 Playwright 서브프로세스 지원
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from db.database import init_db
from crawler.scheduler import start_scheduler
from api.routes import jobs, calendar, notifications, settings, crawl


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    scheduler = start_scheduler()
    yield
    scheduler.shutdown()


app = FastAPI(title="채용 트래커 API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(calendar.router)
app.include_router(notifications.router)
app.include_router(settings.router)
app.include_router(crawl.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# 프로덕션에서 React 정적 파일 서빙
web_dist = Path(__file__).parent / "web" / "dist"
if web_dist.exists():
    app.mount("/", StaticFiles(directory=str(web_dist), html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
