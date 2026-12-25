"""Compiled once per workflow. Every branch ends before another user turn."""
from langgraph.graph import StateGraph, START, END

from . import nodes, interactive
from .state import Flow

ROUTES = {
    "initialize": ["extract", "merge", "respond", "finalize"],
    "extract": ["merge", "finalize"],
    "merge": ["knowledge", "respond", "finalize"],
    "knowledge": ["assess", "finalize"],
    "assess": ["retrieve", "question", "finalize"],
    "retrieve": ["question", "finalize"],
    "question": ["finalize"], "respond": ["finalize"], "finalize": ["end"],
}


def compile_graph(generator, *, instrument=None):
    graph = StateGraph(Flow)

    def step(name):
        async def run(state: Flow):
            t = state["turn"]
            t.nodes.append(name)
            if name == "interpret":
                from .hybrid import interpret
                dest = await interpret(t)
            elif name == "extract":
                dest = await nodes.extract(t, generator)
            elif name == "knowledge" and t.interactive:
                dest = await interactive.identify(t)
            elif name == "retrieve":
                dest = await nodes.retrieve(t)
            else:
                dest = getattr(nodes, "merge_turn" if name == "merge" else name)(t)
            t.decisions.append(dest)
            return {"turn": t}
        return run

    graph.add_edge(START, "initialize")
    # ROUTES also describes the archived offline evaluation stages. The
    # synthetic review is a public extension, never a stage in those traces.
    routes = {**ROUTES, "interpret": ["finalize", "merge", "respond", "extract"],
              "initialize": ["interpret", *ROUTES["initialize"]]}
    for name, targets in routes.items():
        handler = step(name)
        graph.add_node(name, instrument(name, handler) if instrument else handler)
        if len(targets) == 1:
            graph.add_edge(name, END if name == "finalize" else targets[0])
        else:
            graph.add_conditional_edges(name, lambda state: state["turn"].decisions[-1],
                                        {target: target for target in targets})
    return graph.compile()
