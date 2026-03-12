from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class AgentConfig:
    webhook_mcp_endpoint: str
    gdrive_mcp_endpoint: str
    mcp_api_key: str
    gdrive_folder_name: str
    poll_interval_seconds: int
    max_docs_per_query: int
    urgent_conflict_threshold: float
    state_file_path: str
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_use_tls: bool
    email_from: str
    email_to: str

    @classmethod
    def from_env(cls) -> "AgentConfig":
        return cls(
            webhook_mcp_endpoint=os.getenv("WEBHOOK_MCP_ENDPOINT", "").strip(),
            gdrive_mcp_endpoint=os.getenv("GDRIVE_MCP_ENDPOINT", "").strip(),
            mcp_api_key=os.getenv("MCP_API_KEY", "").strip(),
            gdrive_folder_name=os.getenv(
                "GDRIVE_FOLDER_NAME",
                "2410 PROVISION OF AUTONOMOUS VEHICLE FERRYING SERVICE IN SAF CAMPS",
            ).strip(),
            poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", "30")),
            max_docs_per_query=int(os.getenv("MAX_DOCS_PER_QUERY", "5")),
            urgent_conflict_threshold=float(os.getenv("URGENT_CONFLICT_THRESHOLD", "0.75")),
            state_file_path=os.getenv("STATE_FILE_PATH", ".moovita_pm_state.json").strip(),
            smtp_host=os.getenv("SMTP_HOST", "").strip(),
            smtp_port=int(os.getenv("SMTP_PORT", "587")),
            smtp_username=os.getenv("SMTP_USERNAME", "").strip(),
            smtp_password=os.getenv("SMTP_PASSWORD", "").strip(),
            smtp_use_tls=os.getenv("SMTP_USE_TLS", "true").lower() in {"1", "true", "yes"},
            email_from=os.getenv("EMAIL_FROM", "").strip(),
            email_to=os.getenv("EMAIL_TO", "chenghong@moovita.com").strip(),
        )

