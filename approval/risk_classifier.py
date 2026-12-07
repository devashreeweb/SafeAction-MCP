"""Simple server-side risk policy for the MVP."""

def classify_action(tool_name: str) -> str:
    # Creating an external GitHub issue changes a remote resource, so it is HIGH.
    # Unknown actions fail closed and are also HIGH.
    if tool_name == "create_github_issue":
        return "HIGH"
    return "HIGH"
