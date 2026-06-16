"""Usage tracking and monetization via SQLite.

Tracks:
  - Free tier daily usage limits
  - Subscription status and expiry
  - Pay-per-use credit balance

SQLite is zero-dependency and sufficient for single-instance MVP.
"""

import os
import sqlite3
import logging
from datetime import date, datetime, timezone
from typing import Optional

from config import settings

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(settings.data_dir, "usage.db")


class UsageTracker:
    """Thread-safe (SQLite connection per call) usage tracker."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    tier TEXT NOT NULL DEFAULT 'free',
                    api_key TEXT UNIQUE,
                    subscribed INTEGER NOT NULL DEFAULT 0,
                    subscription_expires TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS usage_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    date TEXT NOT NULL,
                    uses INTEGER NOT NULL DEFAULT 0,
                    total_duration_seconds INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                );

                CREATE TABLE IF NOT EXISTS pay_per_use_credits (
                    user_id TEXT PRIMARY KEY,
                    credits INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                );

                CREATE INDEX IF NOT EXISTS idx_usage_log_user_date
                    ON usage_log(user_id, date);
            """)
            conn.commit()
        finally:
            conn.close()

    # ── User management ───────────────────────────────────────────

    def ensure_user(self, user_id: str) -> None:
        """Create user if not exists."""
        conn = self._get_conn()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
                (user_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def get_user(self, user_id: str) -> Optional[dict]:
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    # ── Usage checking ────────────────────────────────────────────

    def check_usage(self, user_id: str) -> dict:
        """Check user's current usage and limits.

        Returns:
            dict with tier, uses_today, uses_limit, remaining, etc.
        """
        self.ensure_user(user_id)
        user = self.get_user(user_id)
        today = date.today().isoformat()
        tier = user["tier"] if user else "free"

        # Count today's uses
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT uses FROM usage_log WHERE user_id = ? AND date = ?",
                (user_id, today),
            ).fetchone()
            uses_today = row["uses"] if row else 0

            # Get pay-per-use credits
            credits_row = conn.execute(
                "SELECT credits FROM pay_per_use_credits WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            credits = credits_row["credits"] if credits_row else 0
        finally:
            conn.close()

        # Determine limits
        subscribed = bool(user["subscribed"]) if user else False
        is_subscribed_pro = subscribed and tier == "pro"
        is_subscribed_business = subscribed and tier == "business"

        if is_subscribed_business:
            uses_limit = 999999
        elif is_subscribed_pro:
            uses_limit = 999999
        else:
            uses_limit = settings.free_daily_uses

        remaining = max(0, uses_limit - uses_today)

        return {
            "tier": tier,
            "uses_today": uses_today,
            "uses_limit": uses_limit,
            "remaining_daily_uses": remaining,
            "is_subscribed": bool(subscribed) if user else False,
            "pay_per_use_credits": credits,
        }

    def can_process(self, user_id: str) -> tuple[bool, str]:
        """Check if user can start a new dubbing job.

        Returns:
            (allowed: bool, reason: str)
        """
        usage = self.check_usage(user_id)

        if usage["remaining_daily_uses"] > 0:
            return True, ""

        if usage["pay_per_use_credits"] > 0:
            return True, ""

        if usage["is_subscribed"]:
            return True, ""

        return False, "已达到每日免费使用上限 ({}次/天)。请订阅Pro套餐或购买按次配额。".format(
            usage["uses_limit"]
        )

    # ── Usage recording ───────────────────────────────────────────

    def record_usage(self, user_id: str, duration_seconds: int = 0) -> None:
        """Record a completed usage."""
        today = date.today().isoformat()
        conn = self._get_conn()
        try:
            conn.execute(
                """INSERT INTO usage_log (user_id, date, uses, total_duration_seconds)
                   VALUES (?, ?, 1, ?)
                   ON CONFLICT(user_id, date) DO UPDATE SET
                       uses = uses + 1,
                       total_duration_seconds = total_duration_seconds + ?""",
                (user_id, today, duration_seconds, duration_seconds),
            )
            conn.commit()
        finally:
            conn.close()

    def deduct_credit(self, user_id: str) -> None:
        """Deduct one pay-per-use credit."""
        conn = self._get_conn()
        try:
            conn.execute(
                """UPDATE pay_per_use_credits
                   SET credits = MAX(0, credits - 1)
                   WHERE user_id = ? AND credits > 0""",
                (user_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def add_credits(self, user_id: str, amount: int) -> None:
        """Add pay-per-use credits (after payment)."""
        self.ensure_user(user_id)
        conn = self._get_conn()
        try:
            conn.execute(
                """INSERT INTO pay_per_use_credits (user_id, credits)
                   VALUES (?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                       credits = credits + ?""",
                (user_id, amount, amount),
            )
            conn.commit()
        finally:
            conn.close()

    # ── Subscription management ───────────────────────────────────

    def set_subscription(
        self, user_id: str, tier: str, subscribed: bool, expires: Optional[str] = None
    ) -> None:
        """Update subscription status."""
        self.ensure_user(user_id)
        conn = self._get_conn()
        try:
            conn.execute(
                """UPDATE users
                   SET tier = ?, subscribed = ?, subscription_expires = ?
                   WHERE user_id = ?""",
                (tier, int(subscribed), expires, user_id),
            )
            conn.commit()
        finally:
            conn.close()


# Global singleton
usage_tracker = UsageTracker()
