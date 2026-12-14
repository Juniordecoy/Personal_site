from email_agent_helpers import (
    load_email_agent_config,
    load_email_tools,
    load_email_agent_workflow,
)


class EmailAgent:

    def __init__(self):
        self.config = load_email_agent_config()
        self.tools = load_email_tools()
        self.workflow = load_email_agent_workflow()

    @property
    def enabled(self):
        return self.config.get("enabled", False)

    @property
    def setup_status(self):
        return self.config.get("setup_status", "unknown")

    def get_status(self):
        return {
            "enabled": self.enabled,
            "setup_status": self.setup_status,
            "tool_count": len(self.tools),
            "workflow_phase": self.workflow.get("current_phase"),
        }