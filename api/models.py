from pydantic import BaseModel
from typing import Optional


class JobOut(BaseModel):
    id: int
    title: str
    company: str
    department: Optional[str]
    url: str
    deadline: Optional[str]
    source: Optional[str]
    collected_at: str
    is_expired: bool
    score: Optional[int] = None
    summary: Optional[str] = None
    strengths: Optional[list[str]] = None
    gaps: Optional[list[str]] = None
    status: Optional[str] = None
    in_calendar: bool = False


class SettingsIn(BaseModel):
    portfolio_text: Optional[str] = None
    fit_score_threshold: Optional[int] = None
    max_daily_notifications: Optional[int] = None
    crawl_mode: Optional[str] = None
    filter_keywords: Optional[list[str]] = None
    notification_channel: Optional[str] = None


class StatusUpdate(BaseModel):
    status: str


class CalendarAddRequest(BaseModel):
    memo: Optional[str] = None


class MemoUpdate(BaseModel):
    memo: str
