import json
import os
from pathlib import Path

PLANS = json.loads(Path("config/plans.json").read_text(encoding="utf-8"))["plans"]
STRIPE = json.loads(Path("config/stripe_plans.json").read_text(encoding="utf-8"))

def format_status() -> str:
    lines = [f"DilloMem | Stripe: {STRIPE['account_id']}"]
    for key, cfg in PLANS.items():
        lines.append(
            f"- {key.upper()} ({cfg['price_pln']} zł): "
            f"{cfg['memes_per_week']} memów / {cfg['reels_per_week']} rolek, "
            f"pobrania {cfg['downloads_per_week']}, udost. {cfg['shares_per_week']}, "
            f"{cfg['max_resolution']}"
        )
    return "\n".join(lines)

def verify_webhook_secret(header_secret: str | None) -> bool:
    expected = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
    return bool(expected) and header_secret == expected

if __name__ == "__main__":
    print(format_status())
