"""Local Streamlit human-approval dashboard."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
    
import os
import streamlit as st
from dotenv import load_dotenv

from database.db import init_db, list_requests, list_audit_events
from approval.service import approve_and_execute, reject_action

load_dotenv()
init_db()

st.set_page_config(page_title="SafeAction MCP", page_icon="🛡️", layout="wide")
st.title("🛡️ SafeAction MCP")
st.caption("Human-in-the-loop approval dashboard · Local development MVP")

password = os.getenv("DASHBOARD_PASSWORD", "")
if password:
    entered = st.text_input("Dashboard password", type="password")
    if entered != password:
        st.info("Enter the password configured in your .env file.")
        st.stop()

mode = os.getenv("EXECUTION_MODE", "mock").upper()
repo = os.getenv("GITHUB_REPOSITORY", "Not configured")
st.info(f"Execution mode: **{mode}** · GitHub repository: **{repo}**")

requests = list_requests(limit=100)
pending = [r for r in requests if r["status"] == "pending"]
executed = [r for r in requests if r["status"] == "executed"]
rejected = [r for r in requests if r["status"] == "rejected"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total requests", len(requests))
c2.metric("Pending approval", len(pending))
c3.metric("Executed", len(executed))
c4.metric("Rejected", len(rejected))

st.subheader("Requests awaiting approval")
if not pending:
    st.success("No pending requests. Submit one through the MCP server to see it here.")
else:
    for item in pending:
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown(f"**{item['tool_name']}** · `HIGH RISK`")
                st.caption(f"Request ID: {item['id']} · Created: {item['created_at']}")
                st.markdown(f"**Title:** {item['arguments'].get('title', '')}")
                body = item["arguments"].get("body", "")
                if body:
                    st.write(body)
            with right:
                st.warning("Human approval required")
                if st.button("Approve & execute", key=f"approve_{item['id']}", type="primary"):
                    result = approve_and_execute(item["id"])
                    if result["ok"]:
                        st.success(result["message"])
                        st.json(result.get("result", {}))
                    else:
                        st.error(result["message"])
                    st.rerun()
                if st.button("Reject", key=f"reject_{item['id']}"):
                    result = reject_action(item["id"])
                    if result["ok"]:
                        st.success(result["message"])
                    else:
                        st.error(result["message"])
                    st.rerun()

st.subheader("Request history")
if requests:
    history_rows = [
        {
            "Request ID": r["id"],
            "Tool": r["tool_name"],
            "Risk": r["risk"],
            "Status": r["status"],
            "Created": r["created_at"],
            "Title": r["arguments"].get("title", ""),
        }
        for r in requests
    ]
    st.dataframe(history_rows, use_container_width=True, hide_index=True)
else:
    st.write("No requests yet.")

with st.expander("Audit log"):
    events = list_audit_events(limit=200)
    if events:
        st.dataframe(events, use_container_width=True, hide_index=True)
    else:
        st.write("No audit events yet.")

st.caption("Security note: keep this dashboard bound to localhost. Do not expose it publicly without authentication and deployment hardening.")
