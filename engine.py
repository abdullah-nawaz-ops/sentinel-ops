import os
import sys
import json
import time
import subprocess
from datetime import datetime
import psutil
import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_REPO = os.getenv("GITHUB_REPO", "abdullah-nawaz-ops/sentinel-ops")

LOG_FILE = "target_app.log"
INCIDENTS_FILE = "incidents.json"
PID_FILE = "target_app.pid"

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


def get_system_metrics():
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
    }


def is_service_running():
    if not os.path.exists(PID_FILE):
        return False, None
    try:
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
        if psutil.pid_exists(pid):
            proc = psutil.Process(pid)
            if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                return True, pid
    except Exception:
        pass
    return False, None


def start_target_service():
    proc = subprocess.Popen(
        [sys.executable, "target_app.py"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    with open(PID_FILE, "w") as f:
        f.write(str(proc.pid))
    time.sleep(1)
    return proc.pid


def read_recent_logs(lines=15):
    if not os.path.exists(LOG_FILE):
        return "No log output available."
    with open(LOG_FILE, "r") as f:
        return "".join(f.readlines()[-lines:])


def diagnose_with_gemini(log_snippet, metrics):
    if not client:
        return {
            "severity": "HIGH",
            "root_cause": "GEMINI_API_KEY missing; fallback rule-based crash detection triggered.",
            "remediation": "Restarted target_app.py process cleanly.",
            "prevention": "Set valid GEMINI_API_KEY in .env for deep AI root-cause analysis.",
        }

    prompt = f"""You are an expert Linux Site Reliability Engineer (SRE).
Analyze this service crash log and system metrics, then respond strictly in valid JSON with keys:
"severity" (LOW, MEDIUM, HIGH, or CRITICAL),
"root_cause" (1-2 concise sentences),
"remediation" (what was done to restore service),
"prevention" (1 actionable engineering fix).

System Metrics: {json.dumps(metrics)}
Recent Logs:
{log_snippet}
"""
    try:
        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
        )
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        return json.loads(raw)
    except Exception as e:
        return {
            "severity": "HIGH",
            "root_cause": f"Service exited unexpectedly. (AI parser note: {str(e)[:80]})",
            "remediation": "Watchdog automatically spawned a fresh worker process.",
            "prevention": "Inspect connection pool limits and add memory ceiling alerts.",
        }


def create_github_issue(incident):
    if not GITHUB_TOKEN or "PASTE_" in GITHUB_TOKEN:
        return "Skipped (No GitHub token configured)"

    url = f"https://api.github.com/repos/{GITHUB_REPO}/issues"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    title = f"[SentinelOps Incident] {incident['severity']}: Payment-Worker Crash Auto-Healed"
    body = (
        f"### Automated Incident Report - SentinelOps\n"
        f"- **Detected At:** `{incident['timestamp']}`\n"
        f"- **Severity:** `{incident['severity']}`\n"
        f"- **Status:** Auto-Healed (New PID: `{incident['new_pid']}`)\n"
        f"- **System Snapshot:** CPU `{incident['metrics']['cpu_percent']}%` | RAM `{incident['metrics']['memory_percent']}%`\n\n"
        f"#### AI Root Cause Diagnosis\n{incident['diagnosis']['root_cause']}\n\n"
        f"#### Remediation Executed\n{incident['diagnosis']['remediation']}\n\n"
        f"#### Recommended Prevention\n{incident['diagnosis']['prevention']}\n\n"
        f"#### Log Tail\n```log\n{incident['logs']}\n```\n"
    )
    try:
        resp = requests.post(url, headers=headers, json={"title": title, "body": body}, timeout=10)
        if resp.status_code == 201:
            return resp.json().get("html_url")
        return f"GitHub API Error {resp.status_code}: {resp.text[:100]}"
    except Exception as e:
        return f"Request Failed: {str(e)[:80]}"


def save_incident(incident):
    incidents = []
    if os.path.exists(INCIDENTS_FILE):
        try:
            with open(INCIDENTS_FILE, "r") as f:
                incidents = json.load(f)
        except Exception:
            incidents = []
    incidents.insert(0, incident)
    with open(INCIDENTS_FILE, "w") as f:
        json.dump(incidents[:25], f, indent=2)


def run_health_check_cycle():
    metrics = get_system_metrics()
    running, pid = is_service_running()

    if running:
        return {"status": "HEALTHY", "pid": pid, "metrics": metrics}

    logs = read_recent_logs()
    diagnosis = diagnose_with_gemini(logs, metrics)
    new_pid = start_target_service()

    incident = {
        "timestamp": metrics["timestamp"],
        "severity": diagnosis.get("severity", "HIGH"),
        "new_pid": new_pid,
        "metrics": metrics,
        "diagnosis": diagnosis,
        "logs": logs,
        "github_issue_url": "Pending...",
    }
    issue_url = create_github_issue(incident)
    incident["github_issue_url"] = issue_url
    save_incident(incident)

    return {"status": "HEALED", "pid": new_pid, "incident": incident}


if __name__ == "__main__":
    print("Starting SentinelOps Watchdog Loop (Ctrl+C to stop)...")
    if not is_service_running()[0]:
        pid = start_target_service()
        print(f"[INIT] Started target_app.py with PID {pid}")

    while True:
        result = run_health_check_cycle()
        if result["status"] == "HEALED":
            inc = result["incident"]
            print(f"\n[ALERT -> HEALED] Severity: {inc['severity']} | New PID: {result['pid']}")
            print(f"Root Cause: {inc['diagnosis']['root_cause']}")
            print(f"GitHub Issue: {inc['github_issue_url']}\n")
        else:
            print(f"[OK] PID {result['pid']} | CPU: {result['metrics']['cpu_percent']}% | RAM: {result['metrics']['memory_percent']}%")
        time.sleep(3)
