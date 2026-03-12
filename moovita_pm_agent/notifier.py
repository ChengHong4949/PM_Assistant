from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Sequence

from moovita_pm_agent.config import AgentConfig
from moovita_pm_agent.models import ConflictAssessment, DriveDocument, StakeholderMessage


class EmailNotifier:
    def __init__(self, config: AgentConfig) -> None:
        self.config = config

    def is_configured(self) -> bool:
        return bool(self.config.smtp_host and self.config.email_from and self.config.email_to)

    def send_conflict_alert(
        self,
        message: StakeholderMessage,
        assessment: ConflictAssessment,
        documents: Sequence[DriveDocument],
    ) -> None:
        if not self.is_configured():
            raise RuntimeError(
                "SMTP/email configuration missing. Set SMTP_HOST, EMAIL_FROM, EMAIL_TO and related SMTP variables."
            )
        mail = EmailMessage()
        urgency_prefix = "[URGENT] " if assessment.urgent else ""
        mail["Subject"] = f"{urgency_prefix}Moovita PM Conflict Alert - Message {message.id}"
        mail["From"] = self.config.email_from
        mail["To"] = self.config.email_to
        mail.set_content(self._build_email_body(message, assessment, documents))

        with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=20) as smtp:
            if self.config.smtp_use_tls:
                smtp.starttls()
            if self.config.smtp_username:
                smtp.login(self.config.smtp_username, self.config.smtp_password)
            smtp.send_message(mail)

    def _build_email_body(
        self,
        message: StakeholderMessage,
        assessment: ConflictAssessment,
        documents: Sequence[DriveDocument],
    ) -> str:
        reasons = "\n".join(f"- {reason}" for reason in assessment.reasons) or "- No explicit reason."
        missing = (
            "\n".join(f"- {item}" for item in assessment.missing_requirements)
            if assessment.missing_requirements
            else "- None detected."
        )
        doc_lines = []
        for doc in documents:
            location = f" ({doc.url})" if doc.url else ""
            doc_lines.append(f"- {doc.name}{location}")
        matched_docs = "\n".join(doc_lines) if doc_lines else "- No documents returned from Drive search."

        return (
            "Moovita PM Agent has detected a potential stakeholder-request conflict.\n\n"
            f"Message ID: {message.id}\n"
            f"Sender: {message.sender}\n"
            f"Timestamp: {message.timestamp}\n\n"
            "Stakeholder message:\n"
            f"{message.text}\n\n"
            f"Conflict confidence: {assessment.confidence:.2f}\n"
            f"Urgent flag: {assessment.urgent}\n\n"
            "Reasons:\n"
            f"{reasons}\n\n"
            "Potentially unsupported items:\n"
            f"{missing}\n\n"
            "Relevant Drive documents reviewed:\n"
            f"{matched_docs}\n"
        )

