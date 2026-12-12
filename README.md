# 🛡️ SentinelOps — AI Self-Healing Linux Watchdog

SentinelOps is an autonomous Linux process watchdog and incident response system built for **SourceHacks V1**. It monitors system resources and target services, diagnoses failures with Gemini AI (`gemini-3.1-flash-lite`), restarts crashed workers automatically, opens structured GitHub Incident Issues, and surfaces real-time telemetry in a Streamlit dashboard.

## ✨ Key Capabilities
- **Process & System Telemetry:** Tracks CPU, RAM, disk usage, and live target PID state via `psutil`.
- **AI Root-Cause Diagnosis:** Sends crash logs and system snapshots to Gemini (`gemini-3.1-flash-lite`) to extract severity, root cause, remediation summary, and prevention advice.
- **Autonomous Auto-Healing:** Spawns a replacement worker process (`target_app.py`) immediately after detecting termination.
- **Automated Incident Tracking:** Creates a GitHub Issue (`abdullah-nawaz-ops/sentinel-ops`) with diagnostic context and log tails.
- **Live Operator Console:** Provides crash simulation, manual or continuous watchdog execution, incident history, and live log tailing via Streamlit (`app.py`).

## 🧱 Architecture Flow
1. `target_app.py` runs as a monitored worker process (`Payment-Worker`) emitting heartbeats and logs to `target_app.log`.
2. `engine.py` monitors PID health and system metrics; upon failure, it reads recent logs and calls Gemini for structured SRE diagnosis.
3. `engine.py` restarts `target_app.py` with a fresh PID, appends the incident to `incidents.json`, and posts a GitHub Issue via the GitHub REST API.
4. `app.py` renders live metrics, chaos crash controls, AI diagnosis cards, and log output.

## 🚀 Quick Start (Ubuntu / WSL)
- Create virtual environment: `python3 -m venv venv && source venv/bin/activate`
- Install dependencies: `pip install -r requirements.txt`
- Configure `.env` with `GEMINI_API_KEY`, `GITHUB_TOKEN`, and `GITHUB_REPO=abdullah-nawaz-ops/sentinel-ops`
- Launch dashboard: `streamlit run app.py`
