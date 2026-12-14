from dataclasses import dataclass, field


@dataclass
class EmailMessage:
    gmail_id: str
    sender: str
    subject: str
    snippet: str
    received_at: str = ""
    labels: list[str] = field(default_factory=list)
    attachments: list[str] = field(default_factory=list)

@dataclass
class EmailAnalysis:
    category: str = "unknown"
    priority: int = 0
    risk_level: int = 1

    confidence: float = 0.0
    reasoning: str = ""

    recommended_agent: str = "master_agent"
    recommended_action: str = "review"

    supporting_evidence: list[str] = field(default_factory=list)
    suggested_tasks: list[str] = field(default_factory=list)
    recommended_tools: list[str] = field(default_factory=list)