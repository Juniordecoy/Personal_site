from pathlib import Path
import json


EMAIL_AGENT_MEMORY_FILE = Path(
    "static/data/memory/email_agent_memory.json"
)

MAX_EMAIL_HISTORY = 500

def load_email_memory():

    if not EMAIL_AGENT_MEMORY_FILE.exists():
        return {
            "processed_gmail_ids": []
        }

    return json.loads(
        EMAIL_AGENT_MEMORY_FILE.read_text(encoding="utf-8")
    )


def save_email_memory(memory):
    memory["processed_gmail_ids"] = memory["processed_gmail_ids"][-MAX_EMAIL_HISTORY:]

    EMAIL_AGENT_MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)

    EMAIL_AGENT_MEMORY_FILE.write_text(
        json.dumps(memory, indent=4),
        encoding="utf-8"
    )