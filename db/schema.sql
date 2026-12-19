-- 공고 테이블
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    department TEXT,
    url TEXT UNIQUE NOT NULL,
    deadline TEXT,
    description TEXT,
    source TEXT,
    collected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_expired BOOLEAN DEFAULT FALSE
);

-- Fit 점수 테이블
CREATE TABLE IF NOT EXISTS job_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
    score INTEGER,
    summary TEXT,
    strengths TEXT,
    gaps TEXT,
    scored_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 지원 상태 테이블
CREATE TABLE IF NOT EXISTS job_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
    status TEXT DEFAULT 'saved',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 캘린더 테이블
CREATE TABLE IF NOT EXISTS calendar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
    memo TEXT,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 알림 테이블
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
    sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_read BOOLEAN DEFAULT FALSE,
    read_at DATETIME
);

-- 사용자 설정 테이블
CREATE TABLE IF NOT EXISTS user_settings (
    id INTEGER PRIMARY KEY DEFAULT 1,
    portfolio_text TEXT,
    portfolio_filename TEXT,
    fit_score_threshold INTEGER DEFAULT 60,
    max_daily_notifications INTEGER DEFAULT 10,
    crawl_mode TEXT DEFAULT 'all',
    filter_keywords TEXT DEFAULT '[]',
    notification_channel TEXT DEFAULT 'email',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 기본 사용자 설정 삽입
INSERT OR IGNORE INTO user_settings (id) VALUES (1);

-- 인덱스
CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs(url);
CREATE INDEX IF NOT EXISTS idx_jobs_deadline ON jobs(deadline);
CREATE INDEX IF NOT EXISTS idx_job_scores_job_id ON job_scores(job_id);
CREATE INDEX IF NOT EXISTS idx_notifications_is_read ON notifications(is_read);
