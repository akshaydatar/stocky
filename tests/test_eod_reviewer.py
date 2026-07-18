from unittest.mock import MagicMock, patch

from src.nodes.eod_reviewer import eod_reviewer_node


@patch("src.nodes.eod_reviewer.genai.Client")
def test_eod_reviewer_returns_generated_text(mock_client_cls):
    response = MagicMock()
    response.text = "  ## EOD Review\nAll good.  "
    mock_client_cls.return_value.models.generate_content.return_value = response

    result = eod_reviewer_node({"execution_status": {"AAPL": "SUCCESS"}, "proposed_trades": []})

    assert result["eod_review"] == "## EOD Review\nAll good."


@patch("src.nodes.eod_reviewer.genai.Client")
def test_eod_reviewer_falls_back_on_api_error(mock_client_cls):
    mock_client_cls.return_value.models.generate_content.side_effect = RuntimeError("boom")

    result = eod_reviewer_node({"execution_status": {}, "proposed_trades": []})

    assert result["eod_review"] == "Failed to generate EOD review due to an error."
