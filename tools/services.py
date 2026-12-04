SERVICE_REGISTRY = {
    "auth-service": {"status": "DEGRADED", "owner_team": "Identity & Access", "tier": "critical"},
    "payment-api": {"status": "DOWN", "owner_team": "Checkout Core", "tier": "critical"},
    "reporting-worker": {"status": "HEALTHY", "owner_team": "Analytics", "tier": "low"},
}


def get_service_status(service: str) -> dict[str, str]:
    """Look up current health status and owning team for a service."""
    return SERVICE_REGISTRY.get(
        service,
        {"status": "UNKNOWN", "owner_team": "Unassigned", "tier": "unknown"},
    )
