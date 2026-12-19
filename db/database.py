import aiosqlite
import os
from pathlib import Path

DB_PATH = os.getenv("DATABASE_URL", "./job_tracker.db")
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


async def init_db():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript(schema)
        await db.commit()
    await _migrate_db()
    print(f"[DB] Initialized: {DB_PATH}")


async def _migrate_db():
    """기존 DB에 새 컬럼을 안전하게 추가."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute("ALTER TABLE jobs ADD COLUMN description TEXT")
            await db.commit()
            print("[DB] description 컬럼 추가 완료")
        except aiosqlite.OperationalError:
            pass  # 이미 존재하는 컬럼


async def save_jobs(jobs: list[dict]) -> tuple[int, int]:
    """공고 저장 (중복 URL은 스킵). Returns (inserted, skipped)."""
    inserted = 0
    skipped = 0
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        for job in jobs:
            try:
                await db.execute(
                    """
                    INSERT INTO jobs (title, company, department, url, deadline, source)
                    VALUES (:title, :company, :department, :url, :deadline, :source)
                    """,
                    job,
                )
                inserted += 1
            except aiosqlite.IntegrityError:
                skipped += 1
        await db.commit()
    return inserted, skipped


async def mark_expired_jobs(active_urls: list[str]):
    """수집된 URL 목록에 없는 공고를 마감 처리."""
    if not active_urls:
        return
    placeholders = ",".join("?" * len(active_urls))
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE jobs SET is_expired = TRUE WHERE url NOT IN ({placeholders}) AND is_expired = FALSE",
            active_urls,
        )
        await db.commit()


async def get_unscored_jobs() -> list[dict]:
    """아직 fit 점수가 없는 공고 반환 (description 포함)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT j.id, j.title, j.company, j.department, j.url,
                   j.deadline, j.description, j.source
            FROM jobs j
            LEFT JOIN job_scores s ON j.id = s.job_id
            WHERE s.id IS NULL AND j.is_expired = FALSE
            """
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def update_job_descriptions(descriptions: dict) -> None:
    """공고 상세 내용을 DB에 저장. {job_id: description_text}"""
    if not descriptions:
        return
    async with aiosqlite.connect(DB_PATH) as db:
        for job_id, desc in descriptions.items():
            await db.execute(
                "UPDATE jobs SET description = ? WHERE id = ?",
                (desc, job_id),
            )
        await db.commit()


async def save_score(job_id: int, score: int, summary: str, strengths: list, gaps: list):
    import json
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO job_scores (job_id, score, summary, strengths, gaps)
            VALUES (?, ?, ?, ?, ?)
            """,
            (job_id, score, summary, json.dumps(strengths, ensure_ascii=False), json.dumps(gaps, ensure_ascii=False)),
        )
        await db.commit()


async def get_todays_notification_count() -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM notifications WHERE DATE(sent_at) = DATE('now')"
        )
        row = await cursor.fetchone()
        return row[0] if row else 0


async def save_notification(job_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO notifications (job_id) VALUES (?)", (job_id,)
        )
        await db.commit()


async def get_user_settings() -> dict:
    import json
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM user_settings WHERE id = 1")
        row = await cursor.fetchone()
        if row:
            d = dict(row)
            d["filter_keywords"] = json.loads(d.get("filter_keywords") or "[]")
            return d
        return {}


_ALLOWED_SETTINGS_COLUMNS = {
    "portfolio_text", "portfolio_filename", "fit_score_threshold",
    "max_daily_notifications", "crawl_mode", "filter_keywords", "notification_channel",
}


async def update_user_settings(data: dict):
    import json
    filtered = {k: v for k, v in data.items() if k in _ALLOWED_SETTINGS_COLUMNS}
    if not filtered:
        return
    if "filter_keywords" in filtered and isinstance(filtered["filter_keywords"], list):
        filtered["filter_keywords"] = json.dumps(filtered["filter_keywords"], ensure_ascii=False)
    fields = ", ".join(f"{k} = ?" for k in filtered)
    values = list(filtered.values())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE user_settings SET {fields}, updated_at = CURRENT_TIMESTAMP WHERE id = 1",
            values,
        )
        await db.commit()
