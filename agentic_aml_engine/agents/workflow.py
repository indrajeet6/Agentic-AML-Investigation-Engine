from __future__ import annotations

try:
    from langgraph.graph import StateGraph, END
except ImportError:  # pragma: no cover - optional dependency
    class END:  # type: ignore[no-redef]
        pass

    class StateGraph:
        def __init__(self, state_schema):
            self.state_schema = state_schema
            self.nodes = {}
            self.entry_point = None
            self.edges = []
            self.conditional_edges = []

        def add_node(self, name, fn):
            self.nodes[name] = fn

        def set_entry_point(self, name):
            self.entry_point = name

        def add_edge(self, start, end):
            self.edges.append((start, end))

        def add_conditional_edges(self, start, condition, mapping):
            self.conditional_edges.append((start, condition, mapping))

        def compile(self):
            return self

try:
    from agentic_aml_engine.agents.state import AgentState
    from agentic_aml_engine.agents.nodes.hydrator import hydrator_node
    from agentic_aml_engine.agents.nodes.evaluator import evaluator_node
    from agentic_aml_engine.agents.nodes.grounding_gate import grounding_gate_node
    from agentic_aml_engine.agents.nodes.compiler import compiler_node
except ImportError:  # pragma: no cover
    from agents.state import AgentState
    from agents.nodes.hydrator import hydrator_node
    from agents.nodes.evaluator import evaluator_node
    from agents.nodes.grounding_gate import grounding_gate_node
    from agents.nodes.compiler import compiler_node


def _route_after_grounding(state: AgentState) -> str:
    """Route to retry or compile based on grounding verification and retry budget."""
    if state.get("grounding_checks_passed"):
        return "compile"
    if state.get("retry_count", 0) < 2:
        return "retry"
    return "compile"


def build_investigation_workflow() -> StateGraph:
    """
    Compiles the deterministic LangGraph DAG for the AML investigation process,
    including the conditional retry loop from the grounding gate.
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("hydrator", hydrator_node)
    workflow.add_node("evaluator", evaluator_node)
    workflow.add_node("grounding_gate", grounding_gate_node)
    workflow.add_node("compiler", compiler_node)

    workflow.set_entry_point("hydrator")
    workflow.add_edge("hydrator", "evaluator")
    workflow.add_edge("evaluator", "grounding_gate")
    workflow.add_conditional_edges(
        "grounding_gate",
        _route_after_grounding,
        {"retry": "evaluator", "compile": "compiler"},
    )
    workflow.add_edge("compiler", END)
    return workflow.compile()