import asyncio
from typing import Any

import boto3
import httpx

from app.core.config import settings


def _ses_client() -> Any:
    kwargs: dict[str, str] = {"region_name": settings.aws_region}
    if settings.aws_access_key_id:
        kwargs["aws_access_key_id"] = settings.aws_access_key_id
        kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
    return boto3.client("ses", **kwargs)


def _send_email_sync(*, to_email: str, subject: str, body: str) -> None:
    client = _ses_client()
    client.send_email(
        Source=settings.ses_sender_email,
        Destination={"ToAddresses": [to_email]},
        Message={
            "Subject": {"Data": subject, "Charset": "UTF-8"},
            "Body": {"Text": {"Data": body, "Charset": "UTF-8"}},
        },
    )


async def send_email(*, to_email: str, subject: str, body: str) -> None:
    """Send a plain-text email via AWS SES.

    boto3 is synchronous; offloaded to a thread so it doesn't block the
    event loop other requests are running on.
    """
    await asyncio.to_thread(_send_email_sync, to_email=to_email, subject=subject, body=body)


async def send_whatsapp(
    *, to_phone: str, template_id: str, template_params: dict[str, str]
) -> None:
    """Send a pre-registered WhatsApp template message via MSG91.

    `template_id` must already be registered with Meta — WhatsApp Business
    API rejects ad-hoc message bodies for outbound business-initiated
    messages.
    """
    components = [
        {
            "type": "body",
            "parameters": [{"type": "text", "text": value} for value in template_params.values()],
        }
    ]
    async with httpx.AsyncClient(base_url="https://api.msg91.com") as client:
        response = await client.post(
            "/api/v5/whatsapp/whatsapp-outbound-message/bulk/",
            headers={"authkey": settings.msg91_api_key, "content-type": "application/json"},
            json={
                "integrated_number": settings.msg91_whatsapp_integrated_number,
                "content_type": "template",
                "payload": {
                    "messaging_product": "whatsapp",
                    "type": "template",
                    "template": {
                        "name": template_id,
                        "language": {"code": "en", "policy": "deterministic"},
                        "to_and_components": [{"to": [to_phone], "components": components}],
                    },
                },
            },
        )
        response.raise_for_status()
