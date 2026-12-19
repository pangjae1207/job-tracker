"""카카오톡 나에게 메시지 보내기 (카카오 API)."""
import json
import httpx

from config.settings import settings


KAKAO_API_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"


def _build_template(jobs: list[dict]) -> dict:
    items = [
        {
            "title": f"{j['title']} - {j['company']}",
            "description": f"fit {j['score']}점 | 마감: {j.get('deadline') or '미정'}",
            "link": {"web_url": j["url"], "mobile_web_url": j["url"]},
        }
        for j in jobs[:5]  # 카카오 최대 5개
    ]

    base_url = settings.app_base_url
    return {
        "object_type": "list",
        "header_title": f"채용 트래커 - 새 공고 {len(jobs)}개",
        "header_link": {"web_url": base_url, "mobile_web_url": base_url},
        "contents": items,
    }


async def send_kakao(jobs: list[dict]):
    if not jobs:
        return
    token = settings.kakao_access_token
    if not token:
        print("[Kakao] 액세스 토큰 미설정")
        return

    template = _build_template(jobs)

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            KAKAO_API_URL,
            headers={"Authorization": f"Bearer {token}"},
            data={"template_object": json.dumps(template, ensure_ascii=False)},
        )

    if resp.status_code == 200:
        print(f"[Kakao] 발송 완료 ({len(jobs)}개 공고)")
    else:
        print(f"[Kakao] 발송 실패: {resp.status_code} {resp.text}")
