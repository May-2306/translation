"""POST /api/usage/check — query user's current usage and tier status.

Stripe checkout placeholders for subscription management.
"""

from fastapi import APIRouter, HTTPException

from models import UsageCheckRequest, UsageCheckResponse
from services.usage_tracker import usage_tracker

router = APIRouter(tags=["usage"])


@router.post("/api/usage/check", response_model=UsageCheckResponse)
async def check_usage(req: UsageCheckRequest):
    """Check remaining daily uses, tier, and subscription status."""
    try:
        data = usage_tracker.check_usage(req.user_id)
        return UsageCheckResponse(**data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Stripe placeholders (for future integration) ─────────────────

from pydantic import BaseModel


class CheckoutRequest(BaseModel):
    plan: str  # "pro_monthly" | "business_monthly" | "credits_10"


@router.post("/api/stripe/create-checkout")
async def create_checkout(req: CheckoutRequest):
    """Create a Stripe checkout session (placeholder).

    TODO: Integrate with stripe.checkout.Session.create().
    """
    # Mock: return success URL
    return {"url": f"/pricing/success?plan={req.plan}"}


@router.post("/api/stripe/webhook")
async def stripe_webhook(payload: dict):
    """Handle Stripe webhook events (placeholder).

    TODO: Verify signature, handle:
      - checkout.session.completed → activate subscription
      - invoice.payment_failed → downgrade tier
    """
    event_type = payload.get("type", "unknown")
    return {"status": "received", "event": event_type}
