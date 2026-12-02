"""LangGraph orchestration.

idea -> [market || competitors] -> business_model -> financial -> [risk || growth] -> investor
"""
from langgraph.graph import END, START, StateGraph

from .agents import AGENT_CLASSES, build_agents
from .models import AdvisorState, StartupInput

AGENT_ORDER = [c.key for c in AGENT_CLASSES]
AGENT_TITLES = {c.key: c.title for c in AGENT_CLASSES}


def node_name(key: str) -> str:
    # LangGraph forbids node names equal to state keys, hence the suffix.
    return f"{key}_agent"


def build_graph(llm=None):
    agents = build_agents(llm)
    g = StateGraph(AdvisorState)

    def make(agent):
        def node(state: AdvisorState) -> dict:
            return agent.run(state)
        return node

    for key, agent in agents.items():
        g.add_node(node_name(key), make(agent))

    g.add_edge(START, node_name("idea"))
    g.add_edge(node_name("idea"), node_name("market"))          # parallel branch 1
    g.add_edge(node_name("idea"), node_name("competitors"))     # parallel branch 2
    g.add_edge([node_name("market"), node_name("competitors")], node_name("business_model"))
    g.add_edge(node_name("business_model"), node_name("financial"))
    g.add_edge(node_name("financial"), node_name("risk"))       # parallel branch 1
    g.add_edge(node_name("financial"), node_name("growth"))     # parallel branch 2
    g.add_edge([node_name("risk"), node_name("growth")], node_name("investor"))
    g.add_edge(node_name("investor"), END)
    return g.compile()


def run_analysis(startup: StartupInput, llm=None, on_step=None) -> AdvisorState:
    """Run the full 8-agent workflow. Uses Groq when `llm` is available, otherwise DEMO mode.

    on_step(agent_key, completed_count, total) is called after each agent finishes.
    """
    mode = "ai" if (llm is not None and getattr(llm, "available", False)) else "demo"
    graph = build_graph(llm if mode == "ai" else None)
    data = {"startup": startup, "mode": mode, "log": [], "errors": []}
    by_node = {node_name(k): k for k in AGENT_ORDER}
    done = 0
    for chunk in graph.stream(AdvisorState(startup=startup, mode=mode), stream_mode="updates"):
        for node, update in chunk.items():
            if not update:
                continue
            for k, v in update.items():
                if k in ("log", "errors"):
                    data[k] = data[k] + list(v)
                else:
                    data[k] = v
            done += 1
            if on_step:
                on_step(by_node.get(node, node), done, len(AGENT_ORDER))
    return AdvisorState(**data)
