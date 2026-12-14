from agent_registry import AGENT_REGISTRY


def get_agent(agent_name):

    return AGENT_REGISTRY.get(agent_name)


def get_all_agents():

    return AGENT_REGISTRY

def get_agent_clearance(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["clearance_level"]

def get_agent_department(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["department"]

def get_agent_role(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["role"]

def get_agent_max_workload(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["max_workload"]

def get_agent_current_workload(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["current_workload"]

def get_agent_state(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["state"]

def get_agent_status(agent_name):

    agent = get_agent(agent_name)

    if agent is None:
        return None

    return agent["status"]

def get_agent_info(agent_name):

    return get_agent(agent_name)