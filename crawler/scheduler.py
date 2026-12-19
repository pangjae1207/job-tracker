"""APScheduler 기반 크롤링 자동 실행."""
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from db.database import save_jobs, mark_expired_jobs, get_unscored_jobs, get_user_settings, update_job_descriptions
from crawler.linkareer import crawl, fetch_descriptions
from matcher.gemini_matcher import score_jobs
from notifier.dispatcher import dispatch_notifications


async def run_pipeline():
    """크롤링 → 저장 → AI 점수 → 알림 전체 파이프라인."""
    print("[Pipeline] 시작")

    settings = await get_user_settings()
    crawl_mode = settings.get("crawl_mode", "all")
    keywords = settings.get("filter_keywords", []) if crawl_mode == "filter" else None

    # 1. 크롤링
    jobs = await crawl(keywords=keywords)
    if not jobs:
        print("[Pipeline] 수집된 공고 없음")
        return

    # 2. DB 저장 + 만료 처리
    inserted, skipped = await save_jobs(jobs)
    print(f"[Pipeline] 저장: {inserted}개 신규, {skipped}개 중복")
    await mark_expired_jobs([j["url"] for j in jobs])

    # 3. AI 점수 계산
    portfolio = settings.get("portfolio_text", "")
    if not portfolio:
        print("[Pipeline] 포트폴리오 미설정, 점수 계산 스킵")
        return

    unscored = await get_unscored_jobs()
    if not unscored:
        print("[Pipeline] 점수 계산할 공고 없음")
        return

    # 3-1. 상세 페이지 크롤링 (Gemini 채점 정확도 향상)
    print(f"[Pipeline] 상세 내용 수집: {len(unscored)}개")
    descriptions = await fetch_descriptions(unscored)
    if descriptions:
        await update_job_descriptions(descriptions)
        unscored = await get_unscored_jobs()  # description 포함해서 재조회

    # 3-2. Gemini 채점
    print(f"[Pipeline] 점수 계산 대상: {len(unscored)}개")
    await score_jobs(unscored, portfolio)

    # 4. 알림 발송
    threshold = settings.get("fit_score_threshold", 60)
    max_notif = settings.get("max_daily_notifications", 10)
    await dispatch_notifications(threshold=threshold, max_count=max_notif)

    print("[Pipeline] 완료")


def start_scheduler():
    scheduler = AsyncIOScheduler()
    # 하루 3회: 8시, 13시, 19시
    for hour in [8, 13, 19]:
        scheduler.add_job(
            run_pipeline,
            CronTrigger(hour=hour, minute=0),
            id=f"crawl_{hour}",
            name=f"크롤링 파이프라인 {hour}시",
            replace_existing=True,
        )
    scheduler.start()
    print("[Scheduler] 시작 (08:00, 13:00, 19:00 자동 실행)")
    return scheduler


if __name__ == "__main__":
    asyncio.run(run_pipeline())
