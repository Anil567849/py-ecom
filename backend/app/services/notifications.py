"""Fake email sender, used to demo FastAPI BackgroundTasks."""

import asyncio
import logging

logger = logging.getLogger("app.notifications")


async def send_order_confirmation(email: str, order_id: int, total: float) -> None:
    """Pretend to call an email API (SES / SendGrid / Resend). Takes ~2s."""
    await asyncio.sleep(2)  # simulate slow network call
    logger.info("📧 Sent order confirmation to %s: order #%s, total ₹%.2f", email, order_id, total)
