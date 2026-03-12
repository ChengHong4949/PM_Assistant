# Moovita PM Assistant

Persistent project-management agent for moovita.com.

## What it does

For each incoming stakeholder message (from Webhook MCP), the agent:

1. Searches Google Drive documents in folder  
   `2410 PROVISION OF AUTONOMOUS VEHICLE FERRYING SERVICE IN SAF CAMPS`.
2. Compares request text against retrieved document content.
3. Flags potential conflicts (unsupported request, scope/budget expansion, or missing docs).
4. Sends an email to `chenghong@moovita.com` when conflict is urgent or high-confidence.

## Project structure

- `main.py` - CLI entrypoint.
- `moovita_pm_agent/config.py` - environment-driven configuration.
- `moovita_pm_agent/clients.py` - Webhook MCP + GDrive MCP adapters.
- `moovita_pm_agent/analyzer.py` - conflict detection heuristics.
- `moovita_pm_agent/notifier.py` - SMTP email alerts.
- `moovita_pm_agent/service.py` - persistent processing loop + state.
- `tests/test_analyzer.py` - baseline analyzer tests.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` values into your environment (or your process manager secrets):

- `WEBHOOK_MCP_ENDPOINT` - endpoint returning stakeholder messages.
- `GDRIVE_MCP_ENDPOINT` - endpoint supporting `/search`.
- `MCP_API_KEY` - optional bearer token for both MCP endpoints.
- `SMTP_*`, `EMAIL_FROM`, `EMAIL_TO` - email delivery settings.

## Run

Run once (for testing):

```bash
python main.py --run-once --log-level INFO
```

Run continuously:

```bash
python main.py --log-level INFO
```

State is persisted in `.moovita_pm_state.json` by default to avoid reprocessing old messages.

## MCP payload expectations

### Webhook MCP response

```json
{
  "messages": [
    {
      "id": "msg-123",
      "sender": "Stakeholder Name",
      "text": "Please add feature X ASAP",
      "timestamp": "2026-03-12T10:00:00Z"
    }
  ],
  "next_cursor": "cursor-token"
}
```

### GDrive MCP `/search` response

```json
{
  "documents": [
    {
      "id": "file-id",
      "name": "Contract Scope",
      "snippet": "Autonomous vehicle ferrying...",
      "content": "Full or partial text content...",
      "url": "https://drive.google.com/..."
    }
  ]
}
```
