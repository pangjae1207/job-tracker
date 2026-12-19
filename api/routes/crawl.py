"""수동 크롤링 트리거 엔드포인트."""
import asyncio
import concurrent.futures
from fastapi import APIRouter, BackgroundTasks

router = APIRouter(prefix="/api/crawl", tags=["crawl"])

_running = False


@router.post("")
async def trigger_crawl(background_tasks: BackgroundTasks):
    global _running
    if _running:
        return {"ok": False, "message": "이미 크롤링 중입니다"}
    _running = True
    background_tasks.add_task(_run)
    return {"ok": True, "message": "크롤링을 시작했습니다"}


@router.get("/status")
async def crawl_status():
    return {"running": _running}


async def _run():
    """uvicorn의 SelectorEventLoop 밖에서 별도 스레드로 실행 (Windows 호환)."""
    global _running
    try:
        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            await loop.run_in_executor(pool, _run_sync)
    finally:
        _running = False


def _run_sync():
    """별도 스레드에서 asyncio.run() → Windows ProactorEventLoop 자동 사용."""
    from crawler.scheduler import run_pipeline
    asyncio.run(run_pipeline())
