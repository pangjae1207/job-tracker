"""Gmail SMTP 이메일 알림."""
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from config.settings import settings


def _build_html(jobs: list[dict], threshold: int) -> str:
    rows = ""
    for job in jobs:
        rows += f"""
        <tr>
          <td style="padding:12px;border-bottom:1px solid #eee">
            <strong><a href="{escape(job['url'])}" style="color:#2563eb;text-decoration:none">{escape(job['title'])}</a></strong><br>
            <span style="color:#6b7280">{escape(job['company'])}</span>
          </td>
          <td style="padding:12px;border-bottom:1px solid #eee;text-align:center">
            <span style="background:#dbeafe;color:#1d4ed8;padding:4px 10px;border-radius:12px;font-weight:bold">{job['score']}점</span>
          </td>
          <td style="padding:12px;border-bottom:1px solid #eee;color:#6b7280;font-size:13px">
            {escape(job.get('deadline') or '미정')}
          </td>
        </tr>"""

    return f"""
    <html><body style="font-family:sans-serif;max-width:640px;margin:0 auto;padding:20px">
      <h2 style="color:#111827">채용 트래커 - 새 공고 알림</h2>
      <p style="color:#6b7280">fit 점수 {threshold}점 이상 공고 {len(jobs)}개가 새로 발견되었습니다.</p>
      <table style="width:100%;border-collapse:collapse">
        <thead>
          <tr style="background:#f3f4f6">
            <th style="padding:10px;text-align:left">공고</th>
            <th style="padding:10px">점수</th>
            <th style="padding:10px">마감</th>
          </tr>
        </thead>
        <tbody>{rows}</tbody>
      </table>
      <p style="margin-top:20px;font-size:12px;color:#9ca3af">채용 트래커 대시보드에서 확인하세요.</p>
    </body></html>"""


async def send_email(jobs: list[dict], threshold: int = 60):
    if not jobs:
        return
    if not settings.email_user or not settings.email_password:
        print("[Email] 이메일 설정 미완료")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[채용 트래커] 새 공고 {len(jobs)}개 발견"
    msg["From"] = settings.email_user
    msg["To"] = settings.email_to

    msg.attach(MIMEText(_build_html(jobs, threshold), "html", "utf-8"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.email_host,
            port=settings.email_port,
            username=settings.email_user,
            password=settings.email_password,
            start_tls=True,
        )
        print(f"[Email] 발송 완료: {settings.email_to} ({len(jobs)}개 공고)")
    except Exception as e:
        print(f"[Email] 발송 실패: {e}")
