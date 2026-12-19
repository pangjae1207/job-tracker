"""알림 발송 디스패처: 점수 기준 필터 + 채널 라우팅."""
import aiosqlite
import json

from db.database import DB_PATH, get_todays_notification_count, save_notification
from config.settings import settings


async def _get_high_score_jobs(threshold: int, limit: int) -> list[dict]:
    """점수 threshold 이상이면서 아직 알림 미발송인 공고."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT j.id, j.title, j.company, j.url, j.deadline,
                   s.score, s.summary
            FROM jobs j
            JOIN job_scores s ON j.id = s.job_id
            LEFT JOIN notifications n ON j.id = n.job_id
            WHERE s.score >= ?
              AND n.id IS NULL
              AND j.is_expired = FALSE
            ORDER BY s.score DESC
            LIMIT ?
            """,
            (threshold, limit),
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def dispatch_notifications(threshold: int = 60, max_count: int = 10):
    today_count = await get_todays_notification_count()
    remaining = max_count - today_count
    if remaining <= 0:
        print(f"[Notifier] 오늘 최대 알림 수 도달 ({max_count}개)")
        return

    jobs = await _get_high_score_jobs(threshold, remaining)
    if not jobs:
        print("[Notifier] 알림 보낼 공고 없음")
        return

    channel = settings.notification_channel

    if channel in ("email", "both"):
        from notifier.email_notifier import send_email
        await send_email(jobs, threshold=threshold)

    if channel in ("kakao", "both"):
        from notifier.kakao_notifier import send_kakao
        await send_kakao(jobs)

    # 알림 기록
    for job in jobs:
        await save_notification(job["id"])

    print(f"[Notifier] 알림 발송: {len(jobs)}개")
