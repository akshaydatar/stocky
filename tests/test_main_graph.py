from src.main import (
    build_premarket_graph,
    build_eod_graph,
    build_refiner_graph,
    get_compiled_graph,
    get_compiled_eod_graph,
    get_compiled_refiner_graph,
)


def test_premarket_graph_has_expected_nodes():
    workflow = build_premarket_graph()
    expected_nodes = {
        "portfolio_reviewer",
        "screener",
        "researcher",
        "quant",
        "deliberator",
        "reporter",
        "execution",
    }
    assert expected_nodes.issubset(set(workflow.nodes.keys()))


def test_premarket_graph_wires_the_expected_pipeline():
    workflow = build_premarket_graph()
    expected_edges = {
        ("__start__", "portfolio_reviewer"),
        ("portfolio_reviewer", "screener"),
        ("screener", "researcher"),
        ("researcher", "quant"),
        ("quant", "deliberator"),
        ("deliberator", "reporter"),
        ("reporter", "execution"),
        ("execution", "__end__"),
    }
    assert workflow.edges == expected_edges


def test_eod_graph_has_single_node():
    workflow = build_eod_graph()
    assert "eod" in workflow.nodes


def test_refiner_graph_has_single_node():
    workflow = build_refiner_graph()
    assert "refiner" in workflow.nodes


def test_get_compiled_graph_interrupts_before_execution():
    graph = get_compiled_graph()
    # The premarket graph must pause for human ACK/NACK before placing real orders.
    assert graph.interrupt_before_nodes == ["execution"]
    assert graph.interrupt_after_nodes == []


def test_get_compiled_graph_returns_runnable():
    graph = get_compiled_graph()
    assert hasattr(graph, "invoke")
    assert hasattr(graph, "ainvoke")


def test_get_compiled_eod_and_refiner_graphs_return_runnables():
    assert hasattr(get_compiled_eod_graph(), "invoke")
    assert hasattr(get_compiled_refiner_graph(), "invoke")
