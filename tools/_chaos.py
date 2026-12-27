import os

CHAOS_ENABLED = os.getenv("CHAOS", "0").lower() in ("1", "true")
CHAOS_MODE = os.getenv("CHAOS_MODE", "")


def maybe_fail() -> None:
    if not CHAOS_ENABLED:
        return
    if CHAOS_MODE == "500":
        raise RuntimeError("Simulated HTTP 500 from tool backend")
    if CHAOS_MODE == "timeout":
        raise  RuntimeError("Simulated timeout from tool backend") 
    