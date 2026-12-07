"""Input validation for actions requested through MCP."""
from pydantic import BaseModel, Field, ValidationError


class GitHubIssueInput(BaseModel):
    title: str = Field(min_length=5, max_length=120)
    body: str = Field(default="", max_length=10000)


def validate_issue(title: str, body: str = "") -> tuple[str, str]:
    try:
        validated = GitHubIssueInput(title=title.strip(), body=body.strip())
    except ValidationError as exc:
        # Return a compact, user-readable validation message.
        details = "; ".join(
            f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        )
        raise ValueError(f"Invalid GitHub issue request: {details}") from exc
    return validated.title, validated.body
