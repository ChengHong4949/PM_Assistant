from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set

from moovita_pm_agent.analyzer import ConflictAnalyzer
from moovita_pm_agent.clients import GDriveMCPClient, MCPClientError, WebhookMCPClient
from moovita_pm_agent.config import AgentConfig
from moovita_pm_agent.models import ConflictAssessment, StakeholderMessage
from moovita_pm_agent.notifier import EmailNotifier


logger = logging.getLogger(__name__)


@dataclass
class AgentState:
    cursor: Optional[str]
    processed_message_ids: Set[str]

    @classmethod
    def default(cls) -> "AgentState":
        return cls(cursor=None, processed_message_ids=set())


class PMAgentService:
    def __init__(
        self,
        config: AgentConfig,
        webhook_client: WebhookMCPClient,
        drive_client: GDriveMCPClient,
        analyzer: ConflictAnalyzer,
        notifier: EmailNotifier,
    ) -> None:
        self.config = config
        self.webhook_client = webhook_client
        self.drive_client = drive_client
        self.analyzer = analyzer
        self.notifier = notifier
        self.state_path = Path(config.state_file_path)
        self.state = self._load_state()

    def run_forever(self) -> None:
        logger.info("Moovita PM agent started. Polling every %ss.", self.config.poll_interval_seconds)
        while True:
            self.process_once()
            time.sleep(self.config.poll_interval_seconds)

    def process_once(self) -> List[Dict[str, object]]:
        results: List[Dict[str, object]] = []
        try:
            incoming, next_cursor = self.webhook_client.fetch_new_messages(self.state.cursor)
        except MCPClientError:
            logger.exception("Failed to fetch stakeholder messages from webhook MCP.")
            return results

        if next_cursor:
            self.state.cursor = next_cursor

        for message in incoming:
            if message.id in self.state.processed_message_ids:
                continue

            logger.info("Processing message %s from %s", message.id, message.sender)
            assessment, email_sent = self._process_message(message)
            results.append(
                {
                    "message_id": message.id,
                    "is_conflict": assessment.is_conflict,
                    "confidence": assessment.confidence,
                    "urgent": assessment.urgent,
                    "email_sent": email_sent,
                    "reasons": assessment.reasons,
                }
            )
            self.state.processed_message_ids.add(message.id)

        self._save_state()
        return results

    def _process_message(self, message: StakeholderMessage) -> tuple[ConflictAssessment, bool]:
        email_sent = False
        documents = []
        try:
            documents = self.drive_client.search_documents(
                folder_name=self.config.gdrive_folder_name,
                query=message.text,
                limit=self.config.max_docs_per_query,
            )
        except MCPClientError:
            logger.exception("Drive document lookup failed for message %s.", message.id)

        assessment = self.analyzer.assess(message=message, documents=documents)
        logger.info(
            "Message %s conflict=%s confidence=%.2f urgent=%s",
            message.id,
            assessment.is_conflict,
            assessment.confidence,
            assessment.urgent,
        )

        if assessment.is_conflict and (
            assessment.urgent or assessment.confidence >= self.config.urgent_conflict_threshold
        ):
            try:
                self.notifier.send_conflict_alert(message, assessment, documents)
                email_sent = True
                logger.info("Conflict alert email sent for message %s.", message.id)
            except Exception:
                logger.exception("Failed to send email alert for message %s.", message.id)
        return assessment, email_sent

    def _load_state(self) -> AgentState:
        if not self.state_path.exists():
            return AgentState.default()
        try:
            parsed = json.loads(self.state_path.read_text(encoding="utf-8"))
        except Exception:
            logger.warning("Failed to parse existing state file. Starting with fresh state.")
            return AgentState.default()

        cursor = parsed.get("cursor")
        ids = parsed.get("processed_message_ids") or []
        if not isinstance(ids, list):
            ids = []
        return AgentState(cursor=cursor, processed_message_ids=set(str(i) for i in ids))

    def _save_state(self) -> None:
        payload = {
            "cursor": self.state.cursor,
            "processed_message_ids": sorted(self.state.processed_message_ids),
        }
        self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

