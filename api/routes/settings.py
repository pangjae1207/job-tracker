import io
import base64
import asyncio
from pypdf import PdfReader
from fastapi import APIRouter, UploadFile, File, HTTPException

from db.database import get_user_settings, update_user_settings
from config.settings import settings as app_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


async def _extract_pdf_text_with_gemini(pdf_bytes: bytes) -> str:
    """Gemini Vision으로 이미지 기반 PDF 텍스트 추출."""
    import google.generativeai as genai

    genai.configure(api_key=app_settings.gemini_api_key)
    model = genai.GenerativeModel("gemini-2.0-flash")

    pdf_b64 = base64.b64encode(pdf_bytes).decode()

    response = await asyncio.to_thread(
        model.generate_content,
        [
            {
                "inline_data": {
                    "mime_type": "application/pdf",
                    "data": pdf_b64,
                }
            },
            "이 PDF는 취업 포트폴리오입니다. PDF에 있는 모든 텍스트 내용을 빠짐없이 추출해서 그대로 출력해줘. "
            "이름, 연락처, 학력, 기술스택, 프로젝트, 경험, 자격증 등 모든 정보를 포함해줘. "
            "마크다운 형식 없이 순수 텍스트로만 출력해줘.",
        ],
        generation_config={"temperature": 0.1, "max_output_tokens": 4096},
    )
    return response.text.strip()


@router.get("")
async def get_settings():
    return await get_user_settings()


@router.patch("")
async def patch_settings(body: dict):
    allowed = {
        "portfolio_text", "fit_score_threshold", "max_daily_notifications",
        "crawl_mode", "filter_keywords", "notification_channel",
    }
    filtered = {k: v for k, v in body.items() if k in allowed}
    if not filtered:
        raise HTTPException(status_code=400, detail="변경할 설정이 없습니다")
    await update_user_settings(filtered)
    return {"ok": True}


MAX_PDF_BYTES = 10 * 1024 * 1024  # 10MB


@router.post("/portfolio/upload")
async def upload_portfolio(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDF 파일만 업로드 가능합니다")

    content = await file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="파일 크기는 10MB 이하여야 합니다")

    # 1차: pypdf로 텍스트 추출 (텍스트 기반 PDF)
    try:
        reader = PdfReader(io.BytesIO(content))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        text = ""

    # 2차: 이미지 기반 PDF → Gemini OCR
    if not text.strip():
        print(f"[Settings] 이미지 PDF 감지 → Gemini OCR 시도")
        if not app_settings.gemini_api_key:
            raise HTTPException(status_code=422, detail="GEMINI_API_KEY가 없어 이미지 PDF를 읽을 수 없습니다")
        try:
            text = await _extract_pdf_text_with_gemini(content)
            print(f"[Settings] Gemini OCR 완료: {len(text)}자")
        except Exception as e:
            raise HTTPException(status_code=422, detail=f"Gemini OCR 실패: {e}")

    if not text.strip():
        raise HTTPException(status_code=422, detail="PDF에서 텍스트를 추출할 수 없습니다")

    await update_user_settings({
        "portfolio_text": text,
        "portfolio_filename": file.filename,
    })
    return {"ok": True, "filename": file.filename, "chars": len(text)}
