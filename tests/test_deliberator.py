import json
from unittest.mock import MagicMock, patch

from src.nodes.deliberator import deliberator_node


def _mock_response(text):
    response = MagicMock()
    response.text = text
    return response


@patch("src.nodes.deliberator.genai.Client")
def test_deliberator_parses_raw_json(mock_client_cls):
    trades = [
        {
            "ticker": "AAPL",
            "action": "BUY",
            "rationale": "Momentum",
            "confidence": 0.8,
            "estimated_cost": 500,
            "quantity": 3,
        }
    ]
    mock_client_cls.return_value.models.generate_content.return_value = _mock_response(
        json.dumps(trades)
    )

    result = deliberator_node({"daily_budget": 1000, "research_reports": {}, "quant_metrics": {}})

    assert result["proposed_trades"] == trades


@patch("src.nodes.deliberator.genai.Client")
def test_deliberator_strips_markdown_json_fence(mock_client_cls):
    trades = [{"ticker": "MSFT", "action": "HOLD", "rationale": "wait", "confidence": 0.5,
               "estimated_cost": 0, "quantity": 0}]
    fenced = "```json\n" + json.dumps(trades) + "\n```"
    mock_client_cls.return_value.models.generate_content.return_value = _mock_response(fenced)

    result = deliberator_node({"daily_budget": 500, "research_reports": {}, "quant_metrics": {}})

    assert result["proposed_trades"] == trades


@patch("src.nodes.deliberator.genai.Client")
def test_deliberator_includes_strategic_context_in_prompt(mock_client_cls):
    mock_client_cls.return_value.models.generate_content.return_value = _mock_response("[]")

    deliberator_node({
        "daily_budget": 100,
        "research_reports": {},
        "quant_metrics": {},
        "agent_instructions": "Favor low-risk trades.",
    })

    _, kwargs = mock_client_cls.return_value.models.generate_content.call_args
    assert "Favor low-risk trades." in kwargs["contents"]


@patch("src.nodes.deliberator.genai.Client")
def test_deliberator_returns_empty_list_on_invalid_json(mock_client_cls):
    mock_client_cls.return_value.models.generate_content.return_value = _mock_response(
        "not valid json"
    )

    result = deliberator_node({"daily_budget": 100, "research_reports": {}, "quant_metrics": {}})

    assert result["proposed_trades"] == []


@patch("src.nodes.deliberator.genai.Client")
def test_deliberator_returns_empty_list_on_api_error(mock_client_cls):
    mock_client_cls.return_value.models.generate_content.side_effect = RuntimeError("API down")

    result = deliberator_node({"daily_budget": 100, "research_reports": {}, "quant_metrics": {}})

    assert result["proposed_trades"] == []
