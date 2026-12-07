"""Human approval and execution orchestration."""
from database.db import claim_for_execution, finish_execution, reject_request, get_request
from integrations.github_api import create_github_issue


def approve_and_execute(request_id: str) -> dict:
    request = claim_for_execution(request_id)
    if request is None:
        current = get_request(request_id)
        if current is None:
            return {"ok": False, "message": "Request not found."}
        return {
            "ok": False,
            "message": f"Request cannot be approved from status '{current['status']}'.",
        }

    try:
        args = request["arguments"]
        result = create_github_issue(title=args["title"], body=args.get("body", ""))
        finish_execution(request_id, status="executed", result=result, error=None)
        return {"ok": True, "message": "Approved and executed successfully.", "result": result}
    except Exception as exc:
        safe_error = str(exc)[:1000]
        finish_execution(request_id, status="failed", result=None, error=safe_error)
        return {"ok": False, "message": f"Execution failed: {safe_error}"}


def reject_action(request_id: str) -> dict:
    success = reject_request(request_id)
    if not success:
        current = get_request(request_id)
        if current is None:
            return {"ok": False, "message": "Request not found."}
        return {
            "ok": False,
            "message": f"Request cannot be rejected from status '{current['status']}'.",
        }
    return {"ok": True, "message": "Request rejected. No external action was performed."}
