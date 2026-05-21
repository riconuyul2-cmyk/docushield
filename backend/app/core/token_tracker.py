"""Token usage tracking for MiMo API calls."""

import time
import json
import os
from datetime import datetime, date
from collections import defaultdict
from threading import Lock


class TokenTracker:
    """Tracks daily API token consumption across all review pipelines."""

    LOG_FILE = os.path.expanduser("~/projects/docushield/backend/token_usage.jsonl")

    def __init__(self):
        self._lock = Lock()
        self._start_time = time.time()
        self._daily_tokens = defaultdict(int)
        self._daily_calls = defaultdict(int)
        self._reviews = defaultdict(int)
        self._agent_tokens = defaultdict(lambda: defaultdict(int))
        self._history = []

    def _today(self) -> str:
        return date.today().isoformat()

    def record_usage(self, tokens: int, agent: str = "general", review_id: str = ""):
        with self._lock:
            today = self._today()
            self._daily_tokens[today] += tokens
            self._daily_calls[today] += 1
            self._agent_tokens[today][agent] += tokens
            entry = {
                "timestamp": datetime.now().isoformat(),
                "tokens": tokens,
                "agent": agent,
                "review_id": review_id,
                "daily_total": self._daily_tokens[today],
            }
            self._history.append(entry)
            try:
                os.makedirs(os.path.dirname(self.LOG_FILE), exist_ok=True)
                with open(self.LOG_FILE, "a") as f:
                    f.write(json.dumps(entry) + "\n")
            except Exception:
                pass

    def record_review(self):
        with self._lock:
            self._reviews[self._today()] += 1

    def get_stats(self) -> dict:
        today = self._today()
        with self._lock:
            return {
                "date": today,
                "total_tokens_today": self._daily_tokens[today],
                "api_calls_today": self._daily_calls[today],
                "reviews_completed": self._reviews[today],
                "agent_breakdown": dict(self._agent_tokens[today]),
                "uptime_seconds": int(time.time() - self._start_time),
                "budget_used_pct": round(
                    (self._daily_tokens[today] / 8_000_000) * 100, 2
                ),
            }

    def get_history(self, limit: int = 50) -> list:
        with self._lock:
            return self._history[-limit:]

    def get_daily_trend(self, days: int = 7) -> list:
        with self._lock:
            sorted_dates = sorted(self._daily_tokens.keys())[-days:]
            return [
                {"date": d, "tokens": self._daily_tokens[d], "calls": self._daily_calls[d]}
                for d in sorted_dates
            ]
