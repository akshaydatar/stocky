import os
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres import PostgresSaver

from src.state import TradingState
from src.nodes.researcher import researcher_node
from src.nodes.quant import quant_node
from src.nodes.deliberator import deliberator_node
from src.nodes.reporter import reporter_node
from src.nodes.executor import executor_node

def build_graph():
    # Setup Graph
    workflow = StateGraph(TradingState)

    # Add Nodes
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("quant", quant_node)
    workflow.add_node("deliberator", deliberator_node)
    workflow.add_node("reporter", reporter_node)
    workflow.add_node("execution", executor_node)

    # Add Edges
    workflow.set_entry_point("researcher")
    workflow.add_edge("researcher", "quant")
    workflow.add_edge("quant", "deliberator")
    workflow.add_edge("deliberator", "reporter")
    
    # Wait for HITL approval via dashboard
    workflow.add_edge("reporter", "execution")
    workflow.add_edge("execution", END)
    
    return workflow

def get_compiled_graph(checkpointer=None):
    workflow = build_graph()
    
    # An interrupt_before pause requires a checkpointer to save state between node runs.
    if checkpointer:
        return workflow.compile(checkpointer=checkpointer, interrupt_before=["execution"])
    return workflow.compile(interrupt_before=["execution"])

if __name__ == "__main__":
    print("Stocky: LangGraph Trading Assistant logic initialized.")
