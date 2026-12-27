import os
from tools._chaos import maybe_fail;


MOCK_LOGS = {
    "auth-service": [
        "ERROR 2026-12-04T09:58:12Z ConnectionPoolTimeout: Unable to acquire DB connection within 5000ms",
        "WARN  2026-12-04T09:58:15Z Login latency exceeded 3000ms for region eu-west-1",
    ],
    "payment-api": [
        "ERROR 2026-12-04T10:01:04Z HTTP 502 Bad Gateway from upstream gateway",
    ],
}


def fetch_recent_logs(service: str) -> list[str]:
    maybe_fail()
    if os.getenv("CHAOS") == "1":
        mode = os.getenv("CHAOS_MODE", "")
        if mode == "empty":
            return []
        if mode == "wrong_type":
            return "this-is-a-string-not-a-dict"
    """Return recent error logs for a given service name."""
    return MOCK_LOGS.get(service, [f"INFO No recent error logs found for '{service}'."])
