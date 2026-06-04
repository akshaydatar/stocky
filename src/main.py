import os
from langgraph.graph import StateGraph, END

from src.state import TradingState
from src.nodes.portfolio_reviewer import portfolio_reviewer_node
from src.nodes.screener import screener_node
from src.nodes.researcher import researcher_node
from src.nodes.quant import quant_node
from src.nodes.deliberator import deliberator_node
from src.nodes.reporter import reporter_node
from src.nodes.executor import executor_node
from src.nodes.eod_reviewer import eod_reviewer_node
from src.nodes.refiner import refiner_node

def build_premarket_graph():
    workflow = StateGraph(TradingState)
    workflow.add_node("portfolio_reviewer", portfolio_reviewer_node)
    workflow.add_node("screener", screener_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("quant", quant_node)
    workflow.add_node("deliberator", deliberator_node)
    workflow.add_node("reporter", reporter_node)
    workflow.add_node("execution", executor_node)

    workflow.set_entry_point("portfolio_reviewer")
    workflow.add_edge("portfolio_reviewer", "screener")
    workflow.add_edge("screener", "researcher")
    workflow.add_edge("researcher", "quant")
    workflow.add_edge("quant", "deliberator")
    workflow.add_edge("deliberator", "reporter")
    workflow.add_edge("reporter", "execution")
    workflow.add_edge("execution", END)
    return workflow

def build_eod_graph():
    workflow = StateGraph(TradingState)
    workflow.add_node("eod", eod_reviewer_node)
    workflow.set_entry_point("eod")
    workflow.add_edge("eod", END)
    return workflow

def build_refiner_graph():
    workflow = StateGraph(TradingState)
    workflow.add_node("refiner", refiner_node)
    workflow.set_entry_point("refiner")
    workflow.add_edge("refiner", END)
    return workflow

def get_compiled_graph(checkpointer=None):
    workflow = build_premarket_graph()
    if checkpointer:
        return workflow.compile(checkpointer=checkpointer, interrupt_before=["execution"])
    return workflow.compile(interrupt_before=["execution"])

def get_compiled_eod_graph(checkpointer=None):
    workflow = build_eod_graph()
    if checkpointer:
        return workflow.compile(checkpointer=checkpointer)
    return workflow.compile()

def get_compiled_refiner_graph(checkpointer=None):
    workflow = build_refiner_graph()
    if checkpointer:
        return workflow.compile(checkpointer=checkpointer)
    return workflow.compile()

if __name__ == "__main__":
    print("Stocky: LangGraph Trading Assistant logic initialized.")
