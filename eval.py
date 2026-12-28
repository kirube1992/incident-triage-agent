from  models import IncidentInput
from agent import triage_incident


CASES = [
       {
        "incident": IncidentInput(incident_id="INC-1", service="auth-service",
                                  description="Login failures and timeouts in EU region."),
        "expect_severity": "SEV1",
        "expect_escalate": True,
    },
    {
        "incident": IncidentInput(incident_id="INC-2", service="checkout-service",
                                  description="Slow checkout page, occasional 502 errors."),
        "expect_severity": None,
        "expect_escalate": None,
    },
    {
        "incident": IncidentInput(incident_id="INC-3", service="auth-service",
                                  description="Users report calls breaking up and going mute."),
        "expect_severity": None,
        "expect_escalate": True,
    },
    {
        "incident": IncidentInput(incident_id="INC-4", service="does-not-exist",
                                  description="Everything is down everywhere."),
        "expect_severity": None,
        "expect_escalate": True,
    },
    {
        "incident": IncidentInput(incident_id="INC-5", service="auth-service",
                                  description="Intermittent 429 errors."),
        "expect_severity": None,
        "expect_escalate": None,
    },
]


def check(report, case):
    if case["expect_severity"] and report.severity.value != case["expect_severity"]:
        return False, f"severity {report.severity.value} != {case['expect_severity']}"
    if case["expect_escalate"] is not None and report.escalate_to_human != case["expect_escalate"]:
        return False, f"escalate {report.escalate_to_human} != {case['expect_escalate']}"
    return True, "ok"


def main():
    passed = 0
    for i, case in enumerate(CASES, 1):
        try:
            report = triage_incident(case["incident"])
            ok, reason = check(report, case)
        except Exception as exc:
            ok, reason = False, f"exception: {exc}"
        print(f"[{'PASS' if ok else 'FAIL'}] {case['incident'].incident_id}: {reason}")
        passed += int(ok)
    print(f"\nPass rate: {passed}/{len(CASES)}")


if __name__ == "__main__":
    main()