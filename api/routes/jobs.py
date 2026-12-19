import json
import aiosqlite
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from db.database import DB_PATH
from api.models import StatusUpdate

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("")
async def list_jobs(
    sort: str = Query(default="score", pattern="^(score|deadline|company|collected_at)$"),
    status: Optional[str] = None,
    min_score: Optional[int] = None,
    search: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        where_clauses = ["j.is_expired = FALSE"]
        params: list = []

        if status:
            where_clauses.append("js.status = ?")
            params.append(status)
        if min_score is not None:
            where_clauses.append("s.score >= ?")
            params.append(min_score)
        if search:
            where_clauses.append("(j.title LIKE ? OR j.company LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])

        where_sql = " AND ".join(where_clauses)

        order_map = {
            "score": "s.score DESC NULLS LAST",
            "deadline": "CASE WHEN j.deadline IS NULL THEN 1 ELSE 0 END, j.deadline ASC",
            "company": "j.company ASC",
            "collected_at": "j.collected_at DESC",
        }
        order_sql = order_map[sort]

        cursor = await db.execute(
            f"""
            SELECT j.*, s.score, s.summary, s.strengths, s.gaps,
                   js.status,
                   CASE WHEN c.id IS NOT NULL THEN 1 ELSE 0 END as in_calendar
            FROM jobs j
            LEFT JOIN job_scores s ON j.id = s.job_id
            LEFT JOIN job_status js ON j.id = js.job_id
            LEFT JOIN calendar c ON j.id = c.job_id
            WHERE {where_sql}
            ORDER BY {order_sql}
            LIMIT ? OFFSET ?
            """,
            params + [limit, offset],
        )
        rows = await cursor.fetchall()

        jobs = []
        for row in rows:
            d = dict(row)
            d["strengths"] = json.loads(d["strengths"]) if d.get("strengths") else []
            d["gaps"] = json.loads(d["gaps"]) if d.get("gaps") else []
            d["in_calendar"] = bool(d["in_calendar"])
            d["is_expired"] = bool(d["is_expired"])
            jobs.append(d)

        cursor2 = await db.execute(
            f"""
            SELECT COUNT(*) FROM jobs j
            LEFT JOIN job_scores s ON j.id = s.job_id
            LEFT JOIN job_status js ON j.id = js.job_id
            WHERE {where_sql}
            """,
            params,
        )
        total = (await cursor2.fetchone())[0]

    return {"jobs": jobs, "total": total}


@router.get("/{job_id}")
async def get_job(job_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT j.*, s.score, s.summary, s.strengths, s.gaps,
                   js.status, c.memo,
                   CASE WHEN c.id IS NOT NULL THEN 1 ELSE 0 END as in_calendar
            FROM jobs j
            LEFT JOIN job_scores s ON j.id = s.job_id
            LEFT JOIN job_status js ON j.id = js.job_id
            LEFT JOIN calendar c ON j.id = c.job_id
            WHERE j.id = ?
            """,
            (job_id,),
        )
        row = await cursor.fetchone()
        if not row:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="공고를 찾을 수 없습니다")
        d = dict(row)
        d["strengths"] = json.loads(d["strengths"]) if d.get("strengths") else []
        d["gaps"] = json.loads(d["gaps"]) if d.get("gaps") else []
        d["in_calendar"] = bool(d["in_calendar"])
        d["is_expired"] = bool(d["is_expired"])
        return d


@router.patch("/{job_id}/status")
async def update_status(job_id: int, body: StatusUpdate):
    valid = {"saved", "applied", "doc_pass", "interview", "final", "rejected"}
    if body.status not in valid:
        raise HTTPException(status_code=400, detail="유효하지 않은 상태값")

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO job_status (job_id, status) VALUES (?, ?)
            ON CONFLICT(job_id) DO UPDATE SET status = excluded.status, updated_at = CURRENT_TIMESTAMP
            """,
            (job_id, body.status),
        )
        await db.commit()
    return {"ok": True}
