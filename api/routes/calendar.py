import aiosqlite
from fastapi import APIRouter, HTTPException
from typing import Optional

from db.database import DB_PATH

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


@router.get("")
async def get_calendar():
    """마감일 있는 공고 (캘린더용) + 마감일 없는 공고 (별도 목록)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute(
            """
            SELECT j.id, j.title, j.company, j.url, j.deadline,
                   s.score, js.status, c.memo, c.added_at
            FROM calendar c
            JOIN jobs j ON c.job_id = j.id
            LEFT JOIN job_scores s ON j.id = s.job_id
            LEFT JOIN job_status js ON j.id = js.job_id
            ORDER BY CASE WHEN j.deadline IS NULL THEN 1 ELSE 0 END, j.deadline ASC
            """
        )
        rows = await cursor.fetchall()

    with_deadline = []
    no_deadline = []
    for row in rows:
        d = dict(row)
        if d.get("deadline"):
            with_deadline.append(d)
        else:
            no_deadline.append(d)

    return {"with_deadline": with_deadline, "no_deadline": no_deadline}


@router.post("/{job_id}")
async def add_to_calendar(job_id: int, body: dict = {}):
    memo = body.get("memo", "")
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO calendar (job_id, memo) VALUES (?, ?)",
                (job_id, memo),
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            raise HTTPException(status_code=409, detail="이미 캘린더에 추가된 공고입니다")
    return {"ok": True}


@router.delete("/{job_id}")
async def remove_from_calendar(job_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM calendar WHERE job_id = ?", (job_id,))
        await db.commit()
    return {"ok": True}


@router.patch("/{job_id}/memo")
async def update_memo(job_id: int, body: dict):
    memo = body.get("memo", "")
    async with aiosqlite.connect(DB_PATH) as db:
        result = await db.execute(
            "UPDATE calendar SET memo = ? WHERE job_id = ?", (memo, job_id)
        )
        await db.commit()
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="캘린더에 없는 공고입니다")
    return {"ok": True}
