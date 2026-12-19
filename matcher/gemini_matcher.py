"""Gemini API를 이용한 채용 공고 fit 점수 계산 (배치 처리).

변경: 공고 1개당 API 1회 호출 → N개 묶어서 1회 호출
효과: 129회 → ~13회 (batch_size=10 기준) → 무료 쿼터 절약
"""
import asyncio
import json
import re
from typing import Optional

import google.generativeai as genai

from config.settings import settings
from db.database import save_score


BATCH_SYSTEM_PROMPT = """너는 채용 공고와 지원자의 포트폴리오를 비교해서 적합도를 평가하는 전문가야.

[평가 기준]
1. 기술 스택 일치도 (요구 기술 vs 보유 기술)
2. 직무 경험 관련성 (프로젝트, 인턴 경험)
3. 자격 요건 충족 여부 (학력, 전공, 어학 등)
4. 우대 사항 해당 여부

반드시 아래 JSON 배열 형식만 반환해. 다른 텍스트는 절대 포함하지 마.
[
  {
    "job_id": 1,
    "score": 75,
    "summary": "핵심 기술 스택 일치, 관련 프로젝트 경험 있음",
    "strengths": ["강점1", "강점2"],
    "gaps": ["부족한 점1"]
  }
]"""

SINGLE_SYSTEM_PROMPT = """너는 채용 공고와 지원자의 포트폴리오를 비교해서 적합도를 평가하는 전문가야.
반드시 아래 JSON 형식만 반환해. 다른 텍스트는 절대 포함하지 마.
{"score": 75, "summary": "요약", "strengths": ["강점1"], "gaps": ["보완점1"]}"""

_model_single: Optional[genai.GenerativeModel] = None
_model_batch: Optional[genai.GenerativeModel] = None


def _get_model(batch: bool = False) -> Optional[genai.GenerativeModel]:
    global _model_single, _model_batch
    if not settings.gemini_api_key:
        return None
    genai.configure(api_key=settings.gemini_api_key)
    if batch:
        if _model_batch is None:
            _model_batch = genai.GenerativeModel(
                model_name="gemini-2.0-flash",
                system_instruction=BATCH_SYSTEM_PROMPT,
            )
        return _model_batch
    else:
        if _model_single is None:
            _model_single = genai.GenerativeModel(
                model_name="gemini-2.0-flash",
                system_instruction=SINGLE_SYSTEM_PROMPT,
            )
        return _model_single


def _build_batch_prompt(portfolio: str, jobs: list[dict]) -> str:
    """여러 공고를 하나의 프롬프트로."""
    lines = []
    for job in jobs:
        description = (job.get("description") or "").strip()
        desc_part = f" | 상세: {description[:200]}" if description else ""
        lines.append(
            f"job_id={job['id']} | 회사: {job.get('company','')} | "
            f"직무: {job.get('title','')} {job.get('department','') or ''}"
            f"{desc_part}"
        )
    job_text = "\n".join(lines)
    return f"""[지원자 포트폴리오]
{portfolio}

[평가할 공고 목록 - 각 job_id별로 점수 매겨줘]
{job_text}

위 공고들을 모두 평가해서 job_id가 포함된 JSON 배열로 반환해."""


def _build_single_prompt(portfolio: str, job: dict) -> str:
    description = (job.get("description") or "").strip()
    detail_section = (
        f"\n[공고 상세 내용]\n{description}"
        if description
        else "\n(상세 내용 없음 - 직무명 기준으로만 평가)"
    )
    return f"""[지원자 포트폴리오]
{portfolio}

[채용 공고]
회사: {job.get('company', '')}
직무: {job.get('title', '')} {job.get('department', '') or ''}
{detail_section}

위 정보를 바탕으로 적합도를 평가해줘."""


async def _call_with_retry(model, prompt: str, max_tokens: int = 2048, max_retry: int = 3) -> Optional[str]:
    """429 에러 시 지수 백오프 재시도."""
    for attempt in range(max_retry):
        try:
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
                generation_config={"temperature": 0.2, "max_output_tokens": max_tokens},
            )
            return response.text.strip()
        except Exception as e:
            err = str(e)
            if "429" in err or "quota" in err.lower() or "resource" in err.lower():
                wait = 60 * (attempt + 1)  # 60s → 120s → 180s
                print(f"[Matcher] 쿼터 초과 → {wait}초 대기 후 재시도 ({attempt+1}/{max_retry})")
                await asyncio.sleep(wait)
            else:
                print(f"[Matcher] API 오류: {e}")
                return None
    print("[Matcher] 재시도 모두 실패")
    return None


async def score_jobs(jobs: list[dict], portfolio: str, batch_size: int = 10):
    """여러 공고를 배치로 묶어서 점수 계산.

    배치 처리로 API 호출 횟수를 대폭 줄임:
    - 기존: 129개 → 129번 호출
    - 변경: 129개 → ~13번 호출 (batch_size=10)

    무료 티어 한도: 15 RPM, 1500 RPD
    배치 간 5초 대기 → 분당 최대 12배치 → 안전
    """
    model = _get_model(batch=True)
    if model is None:
        print("[Matcher] GEMINI_API_KEY 미설정")
        return

    total = len(jobs)
    saved = 0
    total_batches = (total + batch_size - 1) // batch_size
    print(f"[Matcher] {total}개 공고, {batch_size}개씩 {total_batches}배치 처리 시작")

    for batch_num, batch_start in enumerate(range(0, total, batch_size), 1):
        batch = jobs[batch_start: batch_start + batch_size]
        print(f"[Matcher] 배치 {batch_num}/{total_batches} ({len(batch)}개) ...")

        prompt = _build_batch_prompt(portfolio, batch)
        text = await _call_with_retry(model, prompt, max_tokens=2048)

        if not text:
            print(f"[Matcher] 배치 {batch_num} 실패 → 스킵")
            continue

        # JSON 배열 추출
        arr_match = re.search(r"\[.*?\]", text, re.DOTALL)
        if not arr_match:
            print(f"[Matcher] 배치 {batch_num} 파싱 실패: {text[:120]}")
            continue

        try:
            results = json.loads(arr_match.group())
        except json.JSONDecodeError as e:
            print(f"[Matcher] 배치 {batch_num} JSON 오류: {e}")
            continue

        # job_id로 매핑해서 DB 저장
        id_map = {job["id"]: job for job in batch}
        for r in results:
            job_id = r.get("job_id")
            if job_id is None:
                continue
            job_id = int(job_id)
            if job_id not in id_map:
                continue
            await save_score(
                job_id=job_id,
                score=int(r.get("score", 0)),
                summary=r.get("summary", ""),
                strengths=r.get("strengths", []),
                gaps=r.get("gaps", []),
            )
            saved += 1
            print(f"[Matcher] ✓ {id_map[job_id]['title'][:25]} → {r.get('score')}점")

        # 배치 간 대기 (RPM 여유 확보)
        if batch_start + batch_size < total:
            await asyncio.sleep(5)

    print(f"[Matcher] 완료: {saved}/{total}개 저장")


async def score_job(job: dict, portfolio: str) -> Optional[dict]:
    """단일 공고 점수 계산 (설정 페이지 테스트 / 개별 재채점용)."""
    model = _get_model(batch=False)
    if model is None:
        print("[Matcher] GEMINI_API_KEY 미설정")
        return None

    prompt = _build_single_prompt(portfolio, job)
    text = await _call_with_retry(model, prompt, max_tokens=512)
    if not text:
        return None

    json_match = re.search(r"\{.*\}", text, re.DOTALL)
    if not json_match:
        print(f"[Matcher] 단일 JSON 파싱 실패: {text[:100]}")
        return None

    try:
        return json.loads(json_match.group())
    except json.JSONDecodeError:
        return None
