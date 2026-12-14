import json
from dataclasses import asdict
from pathlib import Path

MASTER_WORK_QUEUE_FILE = Path(
    "static/data/memory/master_agent_memory.json"
)

def save_work_queue(work_queue):

    work_queue_data = []

    for work_item in work_queue:
        work_queue_data.append(asdict(work_item))

    MASTER_WORK_QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)

    MASTER_WORK_QUEUE_FILE.write_text(
        json.dumps(work_queue_data, indent=4),
        encoding="utf-8"
    )


def load_work_queue():

    if not MASTER_WORK_QUEUE_FILE.exists():
        return []

    return json.loads(
        MASTER_WORK_QUEUE_FILE.read_text(encoding="utf-8")
    )