import os
import json
import time
import streamlit as st
from engine import (
    INCIDENTS_FILE,
    get_system_metrics,
    is_service_running,
    read_recent_logs,
    run_health_check_cycle,
    start_target_service,
)

CRASH_FLAG = "trigger_crash.flag"

st.set_page_config(
    page_title="SentinelOps — Self-Healing Linux Watchdog",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ SentinelOps — AI Self-Healing Linux Watchdog")
st.caption("Autonomous process monitoring • Gemini root-cause diagnosis • Auto-recovery • GitHub Incident Issues")

if not is_service_running()[0] and not os.path.exists(CRASH_FLAG):
    start_target_service()

col1, col2, col3 = st.columns([1.2, 1.2, 1.6])

with col1:
    if st.button("💥 Simulate Service Crash", type="primary", use_container_width=True):
        with open(CRASH_FLAG, "w") as f:
            f.write("crash")
        st.warning("Crash flag planted! Now click 'Run Watchdog Cycle Now'.")

with col2:
    if st.button("🩺 Run Watchdog Cycle Now", use_container_width=True):
        with st.spinner("Detecting crash, running Gemini AI diagnosis, healing & opening GitHub Issue..."):
            time.sleep(1.5)
            res = run_health_check_cycle()
        if res["status"] == "HEALED":
            st.success(f"Incident Healed! New PID: {res['pid']}")
        else:
            st.info(f"Service was already healthy (PID: {res['pid']}). Click 'Simulate Service Crash' first.")
        st.rerun()

with col3:
    auto_refresh = st.toggle("Auto-refresh every 3s", value=False)

running, pid = is_service_running()
metrics = get_system_metrics()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Target Service Status", "🟢 HEALTHY" if running else "🔴 DOWN", f"PID: {pid or 'None'}")
m2.metric("CPU Usage", f"{metrics['cpu_percent']}%")
m3.metric("Memory (RAM)", f"{metrics['memory_percent']}%")
m4.metric("Disk Usage", f"{metrics['disk_percent']}%")

st.divider()

left_col, right_col = st.columns([1.3, 1])

with left_col:
    st.subheader("🚨 Incident Response & Gemini AI Root Cause")
    incidents = []
    if os.path.exists(INCIDENTS_FILE):
        try:
            with open(INCIDENTS_FILE, "r") as f:
                incidents = json.load(f)
        except Exception:
            incidents = []

    if not incidents:
        st.info("No incidents recorded yet. Click **Simulate Service Crash** then **Run Watchdog Cycle Now**.")
    else:
        for idx, inc in enumerate(incidents[:6]):
            sev = inc.get("severity", "HIGH")
            ts = inc.get("timestamp", "")
            with st.expander(f"[{sev}] Incident @ {ts} — New PID {inc.get('new_pid')}", expanded=(idx == 0)):
                diag = inc.get("diagnosis", {})
                st.markdown(f"**Root Cause:** {diag.get('root_cause', 'N/A')}")
                st.markdown(f"**Remediation:** {diag.get('remediation', 'N/A')}")
                st.markdown(f"**Prevention:** {diag.get('prevention', 'N/A')}")
                issue_url = inc.get("github_issue_url", "")
                if isinstance(issue_url, str) and issue_url.startswith("http"):
                    st.markdown(f"**GitHub Issue:** [{issue_url}]({issue_url})")
                else:
                    st.caption(f"GitHub Status: {issue_url}")

with right_col:
    st.subheader("📜 Live Target Service Logs (`target_app.log`)")
    st.code(read_recent_logs(20), language="log")

if auto_refresh:
    time.sleep(3)
    st.rerun()
