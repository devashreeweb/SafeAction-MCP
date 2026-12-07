# SafeAction MCP

A beginner-friendly Model Context Protocol (MCP) server demonstrating human-in-the-loop approval for external actions.

## What it does

1. An MCP client calls `request_github_issue`.
2. The server validates the title and body and stores a HIGH-risk request in SQLite.
3. The Streamlit dashboard displays the pending request.
4. A human approves or rejects it.
5. Only an approved request reaches the execution service.
6. Every request and decision is recorded in an audit log.

**Important:** The MCP tool only creates a pending request. It never creates a GitHub issue directly.

## Architecture

```text
AI assistant / MCP client
          |
          | MCP stdio
          v
      MCP server
          |
          +--> Pydantic validation
          |
          +--> SQLite: pending request + audit event
                         |
                         v
                Streamlit dashboard
                    /         \
                Approve       Reject
                   |             |
                   v             v
             Atomic claim     Rejected
                   |
                   v
             Execution service
                /       \
             Mock      GitHub API
                   |
                   v
              SQLite audit log
```

## Requirements

- Python 3.11 or newer
- Git
- macOS, Windows, or Linux

## Setup on macOS

Open Terminal in the project directory:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

The default `.env` setting is `EXECUTION_MODE=mock`. Mock mode does not make a GitHub API call.

## Run the dashboard

Keep the virtual environment activated:

```bash
streamlit run dashboard/app.py
```

Streamlit normally opens the dashboard at `http://localhost:8501`.

## Run the MCP server

Open a **second Terminal window**, go to the project directory, activate the virtual environment, then run:

```bash
python -m server.mcp_server
```

The MCP server uses stdio. It is designed to be launched by an MCP-compatible client, which sends protocol messages over its standard input/output. Do not type normal shell commands into the running server terminal.

Available MCP tools:

- `request_github_issue(title, body)`: validates and stores a pending request; does not execute it.
- `get_request_status(request_id)`: checks a request.
- `list_recent_requests(limit)`: lists recent requests.

## Connect to an MCP client

Configure your MCP-compatible client to launch the server as a subprocess using the absolute path to this project's Python interpreter.

Example configuration shape (replace both paths with your actual paths):

```json
{
  "mcpServers": {
    "safeaction": {
      "command": "/ABSOLUTE/PATH/SafeAction-MCP/.venv/bin/python",
      "args": ["-m", "server.mcp_server"],
      "cwd": "/ABSOLUTE/PATH/SafeAction-MCP"
    }
  }
}
```

Client configuration formats vary. Use the format documented by your chosen MCP client.

## Enable real GitHub issue creation

1. Create a GitHub personal access token with the minimum required repository permission: **Issues: Read and write** for the target repository.
2. Copy `.env.example` to `.env` if you have not already.
3. Set:

```env
EXECUTION_MODE=github
GITHUB_TOKEN=your_token_here
GITHUB_REPOSITORY=your-account/your-repository
```

4. Restart the dashboard and MCP server after changing `.env`.
5. Submit a request and approve it in the dashboard.

Never commit `.env` or paste your token into source code. The repository name is configured on the server; the AI cannot choose an arbitrary repository.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Current MVP limitations

- The dashboard is intended for local use. Do not expose it to the public internet as-is.
- Optional `DASHBOARD_PASSWORD` provides a simple local password gate, not production-grade authentication.
- The MVP has one GitHub write action. Add more integrations only after reviewing their permissions and approval policies.
- Mock mode simulates an issue creation and does not contact GitHub.
- For a production deployment, add authenticated users, CSRF protection, stronger secret management, rate limiting, structured monitoring and a hardened approval service.

## Resume description

**SafeAction MCP — Human-in-the-Loop AI Tool Execution System**
- Built an MCP server that validates AI-requested actions and routes sensitive operations through a human approval workflow.
- Developed a Streamlit approval dashboard with approve/reject controls and SQLite audit logging.
- Integrated GitHub issue creation with mock and API execution modes, input validation and duplicate-execution protection.
