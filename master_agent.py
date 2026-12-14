import uuid

from agent_registry_helpers import (
    get_agent, get_agent_info,
)

from email_agent_gmail import process_recent_messages

from master_agent_models import MasterDecision, WorkItem
from master_agent_workflow import WORK_STATUS
from master_agent_helpers import print_work_queue
from master_agent_memory import save_work_queue, load_work_queue

def collect_work_from_departments():

    department_work = []

    department_work.extend(process_recent_messages())

    return department_work

def review_department_work(department_work):

    for item in department_work:
        print("-" * 60)
        print("Department:", item.source_department)
        print("Category:", item.result.analysis.category)
        print("Priority:", item.result.analysis.priority)
        print("Recommended Agent:", item.result.analysis.recommended_agent)
        print("Recommended Action:", item.result.analysis.recommended_action)

def make_decisions(department_work):

    decisions = []

    for item in department_work:

        assigned_agent = get_agent(
            item.result.analysis.recommended_agent
        )

        if assigned_agent is None:
            print("Skipped decision: unknown agent")
            print("Recommended Agent:", item.result.analysis.recommended_agent)
            continue

        if assigned_agent["status"] != "online":
            print("Skipped decision: agent offline")
            print("Recommended Agent:", item.result.analysis.recommended_agent)
            continue

        if not assigned_agent["accepting_work"]:
            print("Skipped decision: agent not accepting work")
            print("Recommended Agent:", item.result.analysis.recommended_agent)
            continue

        if assigned_agent["current_workload"] >= assigned_agent["max_workload"]:
            print("Skipped decision: agent workload full")
            print("Recommended Agent:", item.result.analysis.recommended_agent)
            continue

        decision = MasterDecision(
            assigned_agent=item.result.analysis.recommended_agent,
            action=item.result.analysis.recommended_action,
            reason=item.result.analysis.reasoning
        )

        decisions.append(decision)

    return decisions

def create_work_queue(department_work, decisions):

    default_status = WORK_STATUS[0]

    work_queue = []

    for item, decision in zip(department_work, decisions):

        agent_info = get_agent_info(
            decision.assigned_agent
        )

        work_item = WorkItem(
            work_id=str(uuid.uuid4()),
            source_department=item.source_department,
            target_agent=decision.assigned_agent,
            assigned_department=agent_info["department"],
            assigned_role=agent_info["role"],
            assigned_agent_state=agent_info["state"],
            assigned_agent_status=agent_info["status"],
            action=decision.action,
            reason=decision.reason,
            work_type=item.result.analysis.category,
            priority=item.result.analysis.priority,
            risk_level=item.result.analysis.risk_level,
            approval_required=(
                    item.result.analysis.risk_level >= 3
            ),
            clearance_required=agent_info["clearance_level"],
            max_agent_workload=agent_info["max_workload"],
            current_agent_workload=agent_info["current_workload"],
            status=default_status,
        )

        work_queue.append(work_item)

    return work_queue

def prioritize_work_queue(work_queue):

    work_queue.sort(
        key=lambda work_item: work_item.priority,
        reverse=True
    )

    return work_queue

def load_master_memory():

    past_work_queue = load_work_queue()

    if past_work_queue:
        print("Last Work Item Loaded:")
        print(past_work_queue[-1]["work_id"])

    print(f"Past Work Queue Loaded: {len(past_work_queue)}")

    return past_work_queue

def execute_master_cycle():

    # Phase 1 - Collect Work
    department_work = collect_work_from_departments()
    print(f"Department Work Collected: {len(department_work)}")

    # Phase 2 - Review Work
    review_department_work(department_work)

    # Phase 3 - Make Decisions
    decisions = make_decisions(department_work)
    print(f"Master Decisions: {len(decisions)}")

    # Phase 4 - Build Work Queue
    work_queue = create_work_queue(department_work, decisions)

    # Phase 5 - Prioritize Work
    work_queue = prioritize_work_queue(work_queue)
    print(f"Work Queue: {len(work_queue)}")
    print_work_queue(work_queue)

    # Phase 6 - Save Memory
    save_master_memory(work_queue)

    return work_queue

def save_master_memory(work_queue):

    save_work_queue(work_queue)

    print("Work queue saved to memory.")

def start_master_agent():

    load_master_memory()

    work_queue = execute_master_cycle()

    return work_queue

def run():

    return start_master_agent()
