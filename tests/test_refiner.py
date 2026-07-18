from unittest.mock import MagicMock, patch

from src.nodes.refiner import refiner_node


@patch("src.nodes.refiner.genai.Client")
def test_refiner_returns_generated_text(mock_client_cls):
    response = MagicMock()
    response.text = "  - Reduce position size\n- Diversify sectors\n- Tighten stops  "
    mock_client_cls.return_value.models.generate_content.return_value = response

    result = refiner_node({"eod_review": "Mixed results today."})

    assert result["refinement_suggestions"] == (
        "- Reduce position size\n- Diversify sectors\n- Tighten stops"
    )


@patch("src.nodes.refiner.genai.Client")
def test_refiner_uses_default_when_no_eod_review(mock_client_cls):
    response = MagicMock()
    response.text = "generic advice"
    mock_client_cls.return_value.models.generate_content.return_value = response

    refiner_node({})

    _, kwargs = mock_client_cls.return_value.models.generate_content.call_args
    assert "No EOD review available." in kwargs["contents"]


@patch("src.nodes.refiner.genai.Client")
def test_refiner_falls_back_on_api_error(mock_client_cls):
    mock_client_cls.return_value.models.generate_content.side_effect = RuntimeError("boom")

    result = refiner_node({"eod_review": "ok"})

    assert result["refinement_suggestions"] == "Failed to generate refinement suggestions."
