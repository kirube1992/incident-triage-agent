import json
import os
from pyexpat.errors import messages
import time
import httpx
from dotenv import load_dotenv
from pydantic import ValidationError

from models import IncidentInput, TriageReport
from tools import fetch_recent_logs, get_service_status

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
BASE_HOST = "https://generativelanguage.googleapis.com"
MODEL_URL = f"{BASE_HOST}/v1beta/models/gemini-flash-lite-latest:generateContent"

TOOL_REGISTRY = {
    "get_service_status": get_service_status,
    "fetch_recent_logs": fetch_recent_logs,
}

SYSTEM_PROMPT = """You are an expert Site Reliability & Security Incident Triage Agent.
Your job is to investigate an incoming incident using the available tools, then produce a final TriageReport.

Available tools:
1. get_service_status(service: str) -> returns service health status, owner_team, and criticality tier.
2. fetch_recent_logs(service: str) -> returns recent error/warning logs for the service.

RULES:
- Respond ONLY with valid JSON (no markdown fences, no extra text).
- If you need more information before deciding, respond with:
  {"action": "call_tool", "tool_name": "<name>", "service": "<service_name>"}
- Set escalate_to_human=true if: severity is SEV1, OR tool failures prevented
  diagnosis, OR the user describes widespread/severe impact even when tools
  return UNKNOWN or empty.
- Once you have gathered service status and logs, respond with the final report:
  {
    "action": "final_answer",
    "report": {
      "incident_id": "<string>",
      "severity": "<SEV1|SEV2|SEV3|SEV4>",
      "root_cause_summary": "<1-2 sentence summary>",
      "recommended_action": "<immediate next step>",
      "escalate_to_human": <true|false>
    }
  }
"""

def call_gemini(messages: list[dict]) -> dict:
    """Send conversation history to Gemini with automatic retries and parse JSON."""
    t0 = time.perf_counter()
    TIMEOUT = httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0)
    if not API_KEY:
        raise ValueError("Missing GEMINI_API_KEY in .env")

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": messages,
        "generationConfig": {"responseMimeType": "application/json"},
    }
    headers = {"Content-Type": "application/json", "X-goog-api-key": API_KEY}

    for attempt in range(1, 4):
        try:
            response = httpx.post(MODEL_URL, headers=headers, json=payload, timeout=TIMEOUT)
            response.raise_for_status()
            data = response.json()
            latency = time.perf_counter() - t0
            usage = data.get("usageMetadata", {})
            print(
                f"[gemini] latency={latency:.2f}s "
                f"prompt_tokens={usage.get('promptTokenCount', '?')} "
                f"output_tokens={usage.get('candidatesTokenCount', '?')}"
            )
            raw_text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(raw_text)
            print("[usageMetadata]", usage)
        # except (httpx.ReadError, httpx.ConnectError, httpx.ReadTimeout, httpx.HTTPStatusError) as exc:
        #     if attempt == 3:
        #         raise
        #     print(f"Network hiccup ({exc.__class__.__name__}), retrying ({attempt}/3)...")
        #     time.sleep(2 * attempt)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            print(f"HTTP {status} from Gemini: {exc.response.text}")
            # Don't retry client bugs like 400 (bad JSON) or 401/403 (bad API key)
            if status in (400, 401, 403, 404) or attempt == 3:
                raise
            # 429 rate limits often need a slightly longer pause than 2 seconds
            wait_time = 5 * attempt if status == 429 else 2 * attempt
            print(f"Retrying in {wait_time}s ({attempt}/3)...")
            time.sleep(wait_time)
        except (httpx.ReadError, httpx.ConnectError, httpx.ReadTimeout) as exc:
            if attempt == 3:
                raise
            print(f"Network hiccup ({exc.__class__.__name__}), retrying ({attempt}/3)...")
            time.sleep(2 * attempt)

def triage_incident(incident: IncidentInput, max_steps: int = 5) -> TriageReport:
    """Run the Observe -> Think -> Act loop until a validated TriageReport is produced."""
    messages = [
        {
            "role": "user",
            "parts": [{"text": f"Triage this incident:\n{incident.model_dump_json(indent=2)}"}],
        }
    ]

    for step in range(1, max_steps + 1):
        print(f"\n--- Step {step}: Thinking ---")
        print(f"\n--- Step {step}: messages sent to LLM ---")
        print(json.dumps(messages, indent=2))
        decision = call_gemini(messages)
        action = decision.get("action")
    
        if action == "call_tool":
            tool_name = decision.get("tool_name")
            service_arg = decision.get("service", incident.service)
            print(f"Tool Call: {tool_name}(service='{service_arg}')")

            tool_fn = TOOL_REGISTRY.get(tool_name)
            # if not tool_fn:
            #     observation = f"Error: Unknown tool '{tool_name}'. Available: {list(TOOL_REGISTRY.keys())}"
            # else:
            #     observation = tool_fn(service_arg)
            if not tool_fn:
                observation = {"error": f"Unknown tool '{tool_name}'. Available: {list(TOOL_REGISTRY.keys())}"}
            else:
                try:
                    observation = tool_fn(service_arg)
                except Exception as exc:
                    observation = {"error": f"Tool '{tool_name}' failed: {exc}"}

            print(f"Observation: {observation}")

            messages.append({"role": "model", "parts": [{"text": json.dumps(decision)}]})
            messages.append(
                {
                    "role": "user",
                    "parts": [{"text": f"Tool '{tool_name}' returned:\n{json.dumps(observation)}"}],
                }
            )

        elif action == "final_answer":
            print("Validating final report with Pydantic...")
            try:
                return TriageReport.model_validate(decision.get("report", {}))
            except ValidationError as err:
                print(f"Validation failed, asking LLM to fix: {err}")
                messages.append({"role": "model", "parts": [{"text": json.dumps(decision)}]})
                messages.append(
                    {
                        "role": "user",
                        "parts": [{"text": f"Your report failed schema validation:\n{err}\nFix it."}],
                    }
                )
        else:
            raise RuntimeError(f"Unexpected LLM action: {decision}")

    raise RuntimeError(f"Agent exceeded max_steps ({max_steps}) without completing triage.")

if __name__ == "__main__":
    sample_incident = IncidentInput(
        incident_id="INC-402",
        service="auth-service",
        description="Multiple users reporting login failures and timeouts across EU region.",
    )
    final_report = triage_incident(sample_incident)
    print("\n=== FINAL VALIDATED TRIAGE REPORT ===")
    print(final_report.model_dump_json(indent=2))
