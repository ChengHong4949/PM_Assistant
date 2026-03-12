import unittest

from moovita_pm_agent.analyzer import ConflictAnalyzer
from moovita_pm_agent.models import DriveDocument, StakeholderMessage


class ConflictAnalyzerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.analyzer = ConflictAnalyzer()

    def test_detects_missing_requirement_conflict(self) -> None:
        msg = StakeholderMessage(
            id="1",
            sender="stakeholder",
            text="Please add real-time drone tracking support urgently.",
            timestamp="2026-03-12T10:00:00Z",
        )
        docs = [
            DriveDocument(
                id="d1",
                name="Scope",
                content="Autonomous vehicle ferrying between camps only. No drone operations included.",
            )
        ]
        result = self.analyzer.assess(msg, docs)
        self.assertTrue(result.is_conflict)
        self.assertTrue(result.urgent)
        self.assertGreater(result.confidence, 0.0)

    def test_no_conflict_when_message_is_supported(self) -> None:
        msg = StakeholderMessage(
            id="2",
            sender="stakeholder",
            text="Need autonomous vehicle ferrying service between SAF camps.",
            timestamp="2026-03-12T10:05:00Z",
        )
        docs = [
            DriveDocument(
                id="d2",
                name="Contract Scope",
                content="Provision of autonomous vehicle ferrying service in SAF camps.",
            )
        ]
        result = self.analyzer.assess(msg, docs)
        self.assertFalse(result.is_conflict)
        self.assertEqual(result.missing_requirements, [])


if __name__ == "__main__":
    unittest.main()

