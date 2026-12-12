import logging
import os
from email.message import EmailMessage
import aiosmtplib
from asgiref.sync import async_to_sync
from App.celery import celery_app


logger = logging.getLogger(__name__)


async def _send_email_async(
    user_email: str, 
    order_id: int, 
    total_amount: float,
    items: list[dict],
    ):

    items_lines = "\n".join(
        f"- {item['name']} (x{item['quantity']}) : {item["quantity"] * item["price"]:.2f})€"
        for item in items
    )

    body = (
        f"Grazie per il tuo ordine #{order_id}!\n\n"
        f"Riepilogo articoli:\n"
        f"{items_lines}\n\n"
        f"Totale pagato: {total_amount:.2f}"
    )
    
    message = EmailMessage()
    message["From"] = "noreply@tuoecommerce.it"
    message["To"] = user_email
    message["Subject"] = f"Conferma ordine {order_id}"
    message.set_content(body)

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
    self, user_email: str, order_id: int, total_amount: float, items: list[dict]
) -> dict:

    logger.info(f"Invio email asincrona a {user_email} per ordine #{order_id}...")

    async_to_sync(_send_email_async)(user_email, order_id, total_amount, items)

    logger.info(f"Email inviata con successo a {user_email}")

    return {"status": "sent", "order_id": order_id}
