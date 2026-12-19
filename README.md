# 채용 트래커 (job-tracker)

링커리어의 채용·인턴·교육·공모전·대외활동 공고를 하루 세 번 자동으로 모으고, Gemini로 내 포트폴리오와의 적합도 점수를 매겨 마감 일정과 함께 보여 주는 개인용 웹앱입니다.

개인 프로젝트 · 기간: 2026.05 · 기술: Python(FastAPI, Playwright, APScheduler, SQLite), React(Vite, Tailwind), Gemini API

## 주요 기능

| 기능 | 설명 |
| --- | --- |
| 자동 수집 | Playwright로 링커리어 5개 카테고리를 크롤링. 매일 8시·13시·19시 실행 (`crawler/scheduler.py`) |
| 마감일 정리 | "선착순", "채용 시 마감" 같은 특수 마감 표기도 구분해서 저장 |
| 적합도 점수 | 공고와 포트폴리오를 Gemini에 보내 0~100점과 한 줄 요약을 받음. 10개씩 묶어 호출해 무료 쿼터를 아낌 (`matcher/gemini_matcher.py`) |
| 대시보드 / 캘린더 | 점수순 공고 목록, 마감일 캘린더 (`web/src/pages`) |
| 알림 | 마감 임박·고득점 공고를 이메일(Gmail SMTP) 또는 카카오톡으로 전송 (`notifier/`) |

## 구조

```
main.py          FastAPI 앱, 시작 시 DB 초기화와 스케줄러 실행
crawler/         링커리어 크롤러, 수집→점수→알림 파이프라인 스케줄
matcher/         Gemini 적합도 점수 (배치 호출)
notifier/        이메일·카카오톡 알림
db/              SQLite 스키마와 접근 함수
api/routes/      jobs, calendar, notifications, settings, crawl API
config/          .env 설정 읽기
web/             React 프런트엔드
```

## 실행 방법 (Windows)

1. `setup.bat`: Python 패키지, Playwright Chromium, 프런트엔드 패키지를 설치하고 `.env`를 만듭니다.
2. `.env`에 Gemini API 키와 이메일 설정을 채웁니다 (`.env.example` 참고).
3. `start.bat`: 백엔드(8000)와 프런트엔드(5173)를 함께 띄웁니다.

| 주소 | 내용 |
| --- | --- |
| http://localhost:5173 | 웹 화면 |
| http://localhost:8000/docs | API 문서 |

## 한계

- 수집 대상은 링커리어 한 곳입니다. 사이트 구조가 바뀌면 크롤러 수정이 필요합니다.
- 개인 PC에서 돌리는 것을 전제로 만들었습니다 (로그인, 다중 사용자 없음).
- 적합도 점수는 Gemini의 판단이라 참고용입니다.

## 피드백

보시고 의견이 있으면 [피드백 남기기](https://github.com/pangjae1207/job-tracker/issues/new?template=feedback.yml)로 편하게 남겨 주세요. 좋았던 점, 아쉬운 점, 질문 모두 환영합니다.
