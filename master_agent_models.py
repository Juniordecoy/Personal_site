from dataclasses import dataclass

from email_agent_results import EmailAgentResult


@dataclass
class MasterInboxItem:
    source_department: str
    result: EmailAgentResult

@dataclass
class MasterDecision:
    assigned_agent: str
    action: str
    reason: str

@dataclass
class WorkItem:
    work_id: str
    source_department: str
    target_agent: str
    assigned_department: str
    assigned_role: str
    assigned_agent_state: str
    assigned_agent_status: str
    action: str
    reason: str
    priority: int
    risk_level: int
    approval_required: bool
    clearance_required: int
    max_agent_workload: int
    current_agent_workload: int

    status: str = "pending"
    work_type: str = "email_review"
