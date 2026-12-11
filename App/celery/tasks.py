import logging
import os
from email.message import EmailMessage
import aiosmtplib
from asgiref.sync import async_to_sync
from App.celery import celery_app


logger = logging.getLogger(__name__)


async def _send_email_async(user_email: str, order_id: int, total_amount: float):
    message = EmailMessage()
    message["From"] = "noreply@tuoecommerce.it"
    message["To"] = user_email
    message["Subject"] = f"Conferma ordine {order_id}"
    message.set_content(
        f"Grazie per il tuo ordine #{order_id}!\n Totale pagato: {total_amount:.2f}€"
    )

    await aiosmtplib.send(
        message,
        hostname=os.getenv("SMTP_HOST", "localhost"),
        port=1025,
    )


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def send_order_confirmation_email(
    self, user_email: str, order_id: int, total_amount: float
) -> dict:

    logger.info(f"Invio email asincrona a {user_email} per ordine #{order_id}...")

    async_to_sync(_send_email_async)(user_email, order_id, total_amount)

    logger.info(f"Email inviata con successo a {user_email}")

    return {"status": "sent", "order_id": order_id}
