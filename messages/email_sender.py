"""
負責透過 Gmail SMTP 發送 HTML 格式的電子郵件。
"""

import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from smtplib import SMTP, SMTPException

from config.config import get_env_var
from config.constants import EmailConfig
from config.logger import setup_logger

logger = setup_logger("email_sender")


def _send_email_sync(subject: str, body: str) -> None:
    """同步發送 Email（供 asyncio.to_thread 呼叫）。"""
    from_email = get_env_var(EmailConfig.EMAIL_ACCOUNT.value)
    from_password = get_env_var(EmailConfig.EMAIL_PASSWORD.value)
    to_email = get_env_var(EmailConfig.RECEIVER_EMAIL.value)

    msg = MIMEMultipart()
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html"))

    try:
        with SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(from_email, from_password)
            server.send_message(msg)
            logger.info("Email 發送成功。")
    except SMTPException as e:
        logger.error(f"SMTP 錯誤：{e}")
    except OSError as e:
        logger.error(f"網路錯誤（Email 發送）：{e}")


async def send_email(subject: str, body: str) -> None:
    """非同步包裝器：在執行緒池中執行同步 SMTP 呼叫。"""
    await asyncio.to_thread(_send_email_sync, subject, body)
