from src.nodes.reporter import reporter_node


def test_reporter_handles_no_proposed_trades():
    result = reporter_node({"proposed_trades": []})
    assert "No trades proposed or deliberation failed." in result["daily_summary"]


def test_reporter_handles_missing_key():
    result = reporter_node({})
    assert "No trades proposed or deliberation failed." in result["daily_summary"]


def test_reporter_formats_each_trade():
    state = {
        "proposed_trades": [
            {"ticker": "AAPL", "action": "BUY", "confidence": 0.9, "rationale": "Strong momentum"},
            {"ticker": "TSLA", "action": "HOLD", "confidence": 0.4, "rationale": "Mixed signals"},
        ]
    }
    result = reporter_node(state)
    summary = result["daily_summary"]
    assert "### AAPL: BUY (Confidence: 0.9)" in summary
    assert "**Rationale**: Strong momentum" in summary
    assert "### TSLA: HOLD (Confidence: 0.4)" in summary
    assert "**Rationale**: Mixed signals" in summary
    assert "Action Required" in summary
