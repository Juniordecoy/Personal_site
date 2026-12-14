from dataclasses import dataclass

from email_agent_models import EmailMessage, EmailAnalysis


@dataclass
class EmailAgentResult:
    email: EmailMessage
    analysis: EmailAnalysis