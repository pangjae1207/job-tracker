import aiosqlite
from fastapi import APIRouter

from db.database import DB_PATH

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
async def list_notifications():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT n.id, n.job_id, n.sent_at, n.is_read, n.read_at,
                   j.title, j.company, j.url, s.score
            FROM notifications n
            JOIN jobs j ON n.job_id = j.id
            LEFT JOIN job_scores s ON j.id = s.job_id
            ORDER BY n.sent_at DESC
            LIMIT 100
            """
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


@router.patch("/{notification_id}/read")
async def mark_read(notification_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            UPDATE notifications
            SET is_read = TRUE, read_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (notification_id,),
        )
        await db.commit()
    return {"ok": True}


@router.get("/unread-count")
async def unread_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM notifications WHERE is_read = FALSE"
        )
        count = (await cursor.fetchone())[0]
    return {"count": count}
