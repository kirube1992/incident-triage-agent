import os

from tools._chaos import maybe_fail;


SERVICE_REGISTRY = {
    "auth-service": {"status": "DEGRADED", "owner_team": "Identity & Access", "tier": "critical"},
    "payment-api": {"status": "DOWN", "owner_team": "Checkout Core", "tier": "critical"},
    "reporting-worker": {"status": "HEALTHY", "owner_team": "Analytics", "tier": "low"},
}


def get_service_status(service: str) -> dict[str, str]:
    maybe_fail()
    if os.getenv("CHAOS") == "1":
        mode = os.getenv("CHAOS_MODE", "")
        if mode == "empty":
            return {}
        if mode == "wrong_type":
            return "this-is-a-string-not-a-dict"
    """Look up current health status and owning team for a service."""
    return SERVICE_REGISTRY.get(
        service,
        {"status": "UNKNOWN", "owner_team": "Unassigned", "tier": "unknown"},
    )
