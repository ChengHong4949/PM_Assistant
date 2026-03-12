from __future__ import annotations

import argparse
import json
import logging

from moovita_pm_agent.analyzer import ConflictAnalyzer
from moovita_pm_agent.clients import GDriveMCPClient, WebhookMCPClient
from moovita_pm_agent.config import AgentConfig
from moovita_pm_agent.notifier import EmailNotifier
from moovita_pm_agent.service import PMAgentService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Moovita persistent PM assistant")
    parser.add_argument(
        "--run-once",
        action="store_true",
        help="Process one batch of messages and exit.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        help="Log level.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    config = AgentConfig.from_env()
    webhook_client = WebhookMCPClient(config.webhook_mcp_endpoint, config.mcp_api_key)
    drive_client = GDriveMCPClient(config.gdrive_mcp_endpoint, config.mcp_api_key)
    notifier = EmailNotifier(config)
    analyzer = ConflictAnalyzer()

    service = PMAgentService(
        config=config,
        webhook_client=webhook_client,
        drive_client=drive_client,
        analyzer=analyzer,
        notifier=notifier,
    )
    if args.run_once:
        results = service.process_once()
        print(json.dumps(results, indent=2))
        return
    service.run_forever()


if __name__ == "__main__":
    main()

