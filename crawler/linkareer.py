"""링커리어 크롤러 - 전체 카테고리 수집"""
import asyncio
import re
from datetime import date
from playwright.async_api import async_playwright, Page

# 수집할 카테고리 목록 (표시명, URL 경로)
TARGET_CATEGORIES = [
    ("채용공고", "https://linkareer.com/list/recruit"),
    ("인턴",    "https://linkareer.com/list/intern"),
    ("교육",    "https://linkareer.com/list/education"),
    ("공모전",  "https://linkareer.com/list/contest"),
    ("대외활동", "https://linkareer.com/list/activity"),
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


SPECIAL_DEADLINES = [
    (r'선착순',           '선착순'),
    (r'채용\s*시\s*마감', '채용시마감'),
    (r'채용\s*확정',      '채용시마감'),
    (r'상시\s*모집',      '상시모집'),
    (r'상시\s*채용',      '상시모집'),
    (r'상시',             '상시모집'),
    (r'기간\s*없음',      '상시모집'),
]


def _parse_deadline(text: str) -> str | None:
    """날짜 또는 특수 마감 유형 반환."""
    # 특수 유형 먼저 체크
    for pattern, label in SPECIAL_DEADLINES:
        if re.search(pattern, text):
            return label

    # YYYY.MM.DD
    m = re.search(r'(\d{4}[./]\d{2}[./]\d{2})', text)
    if m:
        return m.group(1).replace("/", ".")

    # YY.MM.DD
    m = re.search(r'(\d{2}[./]\d{2}[./]\d{2})', text)
    if m:
        parts = m.group(1).replace("/", ".").split(".")
        return f"20{parts[0]}.{parts[1]}.{parts[2]}"

    # MM/DD 형식 (~06/01)
    m = re.search(r'~\s*(\d{1,2})[./](\d{2})', text)
    if m:
        y = date.today().year
        return f"{y}.{int(m.group(1)):02d}.{m.group(2)}"

    return None


def _is_expired(deadline_str: str | None) -> bool:
    """날짜형 마감일만 체크. 특수 유형은 만료 아님."""
    if not deadline_str:
        return False
    # 특수 유형은 만료 처리 안 함
    if not re.match(r'\d{4}', deadline_str):
        return False
    try:
        parts = deadline_str.replace("-", ".").split(".")
        if len(parts) == 3:
            y = int(parts[0]) if len(parts[0]) == 4 else 2000 + int(parts[0])
            return date(y, int(parts[1]), int(parts[2])) < date.today()
    except Exception:
        pass
    return False


async def _scroll_to_bottom(page: Page, pause: float = 1.5, max_scrolls: int = 15):
    prev_count = 0
    for _ in range(max_scrolls):
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await asyncio.sleep(pause)
        cur_count = await page.evaluate(
            "document.querySelectorAll('a[href*=\"/activity/\"]').length"
        )
        if cur_count == prev_count:
            break
        prev_count = cur_count


async def _crawl_category(page: Page, category: str, url: str, keywords: list[str] | None) -> list[dict]:
    print(f"[Crawler] {category} 수집 중: {url}")
    try:
        await page.goto(url, wait_until="networkidle", timeout=30000)
    except Exception:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
    await asyncio.sleep(2)

    # 페이지가 빈 경우 확인
    body_text = await page.inner_text("body")
    if len(body_text.strip()) < 100:
        print(f"[Crawler] {category}: 페이지 로드 실패 or 빈 페이지")
        return []

    await _scroll_to_bottom(page)

    raw_links = await page.eval_on_selector_all(
        'a[href*="/activity/"]',
        """els => els.map(e => {
            const card = e.closest('li, article, [class*=item], [class*=card], [class*=Item], [class*=Card]') || e.parentElement || e;
            return {href: e.href, text: card.innerText || e.innerText || ''};
        })"""
    )

    jobs = []
    seen = set()

    for link in raw_links:
        href = link.get("href", "")
        if not re.search(r'/activity/\d+', href):
            continue
        if href in seen:
            continue
        seen.add(href)

        text = link.get("text", "")
        lines = [l.strip() for l in text.split("\n") if l.strip()]

        # 숫자만 있는 줄 건너뛰고 실제 제목 찾기
        title = ""
        company = "알 수 없음"
        for i, line in enumerate(lines):
            if not line.strip().lstrip('0123456789').strip():
                continue  # 순수 숫자 줄 스킵
            if len(line) < 2:
                continue
            title = line
            company = lines[i + 1] if i + 1 < len(lines) else "알 수 없음"
            if len(company) > 60 or not company.strip().lstrip('0123456789').strip() == company:
                company = "알 수 없음"
            break

        if not title:
            continue

        deadline = _parse_deadline(text)

        if _is_expired(deadline):
            continue
        if "마감되었" in text or "접수마감" in text:
            continue

        if keywords:
            if not any(kw in f"{title} {company}" for kw in keywords):
                continue

        jobs.append({
            "title": title[:100],
            "company": company[:60],
            "department": category,
            "url": href,
            "deadline": deadline,
            "source": "linkareer",
        })

    print(f"[Crawler] {category}: {len(jobs)}개")
    return jobs


async def scrape_job_detail(page: Page, url: str) -> str:
    """공고 상세 페이지에서 직무 내용 텍스트 추출."""
    try:
        await page.goto(url, wait_until="networkidle", timeout=25000)
    except Exception:
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        except Exception:
            return ""

    await asyncio.sleep(2)

    # 링커리어 상세 페이지 컨텐츠 선택자 (우선순위 순)
    selectors = [
        '[class*="activityDetail"]',
        '[class*="detail-content"]',
        '[class*="DetailContent"]',
        '[class*="content-body"]',
        'article',
        'main',
    ]

    for selector in selectors:
        try:
            el = await page.query_selector(selector)
            if el:
                text = await el.inner_text()
                clean = text.strip()
                if len(clean) > 150:
                    return clean[:4000]
        except Exception:
            continue

    # 폴백: body 전체 텍스트에서 앞부분 사용
    try:
        text = (await page.inner_text("body")).strip()
        if len(text) > 200:
            return text[:4000]
    except Exception:
        pass

    return ""


async def fetch_descriptions(jobs: list[dict], max_jobs: int = 20) -> dict:
    """여러 공고의 상세 내용을 크롤링. {job_id: description_text} 반환."""
    if not jobs:
        return {}

    results = {}
    targets = jobs[:max_jobs]

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=USER_AGENT, locale="ko-KR")
        page = await context.new_page()

        for job in targets:
            desc = await scrape_job_detail(page, job["url"])
            if desc:
                results[job["id"]] = desc
                print(f"[Crawler] 상세 수집 완료: {job['title'][:30]} ({len(desc)}자)")
            else:
                print(f"[Crawler] 상세 수집 실패: {job['title'][:30]}")
            await asyncio.sleep(1.5)

        await browser.close()

    print(f"[Crawler] 상세 수집: {len(results)}/{len(targets)}개")
    return results


async def crawl(keywords: list[str] | None = None) -> list[dict]:
    all_jobs = []
    seen_urls = set()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=USER_AGENT, locale="ko-KR")
        page = await context.new_page()

        for category, url in TARGET_CATEGORIES:
            jobs = await _crawl_category(page, category, url, keywords)
            for job in jobs:
                if job["url"] not in seen_urls:
                    seen_urls.add(job["url"])
                    all_jobs.append(job)
            await asyncio.sleep(1)

        await browser.close()

    print(f"[Crawler] 전체 수집 완료: {len(all_jobs)}개")
    return all_jobs


if __name__ == "__main__":
    asyncio.run(crawl())
