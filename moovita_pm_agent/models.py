from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class StakeholderMessage:
    id: str
    sender: str
    text: str
    timestamp: str


@dataclass
class DriveDocument:
    id: str
    name: str
    snippet: str = ""
    content: str = ""
    url: str = ""


@dataclass
class ConflictAssessment:
    is_conflict: bool
    confidence: float
    reasons: List[str] = field(default_factory=list)
    missing_requirements: List[str] = field(default_factory=list)
    matched_documents: List[str] = field(default_factory=list)
    urgent: bool = False

