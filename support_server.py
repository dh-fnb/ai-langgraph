from support_handoff import build_support_graph


# Agent Server assigns its own checkpointer when loading the graph.
graph = build_support_graph().compile()
