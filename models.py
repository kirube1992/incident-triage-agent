from enum import Enum
from pydantic import BaseModel, Field


class Severity(str, Enum):
    SEV1 = "SEV1"  # Critical outage / production down
    SEV2 = "SEV2"  # Major degradation / high impact
    SEV3 = "SEV3"  # Minor issue / workaround exists
    SEV4 = "SEV4"  # Low priority / cosmetic


class IncidentInput(BaseModel):
    incident_id: str = Field(..., description="Unique ticket or alert ID, e.g., INC-101")
    service: str = Field(..., description="Affected service name, e.g., auth-service")
    description: str = Field(..., description="Raw alert message or user bug report")


class TriageReport(BaseModel):
    incident_id: str
    severity: Severity
    root_cause_summary: str = Field(..., description="Concise 1-2 sentence explanation")
    recommended_action: str = Field(..., description="Immediate next step for on-call engineer")
    escalate_to_human: bool = Field(..., description="True if human page is required immediately")
 