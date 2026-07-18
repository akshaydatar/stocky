from unittest.mock import patch

from src.nodes.researcher import researcher_node


@patch("src.nodes.researcher.TavilyClient")
def test_researcher_joins_result_contents(mock_client_cls):
    mock_client_cls.return_value.search.return_value = {
        "results": [{"content": "News item one"}, {"content": "News item two"}]
    }

    result = researcher_node({"target_tickers": ["AAPL"]})

    assert result["research_reports"]["AAPL"] == "News item one\nNews item two"


@patch("src.nodes.researcher.TavilyClient")
def test_researcher_notes_no_results(mock_client_cls):
    mock_client_cls.return_value.search.return_value = {"results": []}

    result = researcher_node({"target_tickers": ["ZZZZ"]})

    assert result["research_reports"]["ZZZZ"] == "No significant news found."


@patch("src.nodes.researcher.TavilyClient")
def test_researcher_records_error_message_on_failure(mock_client_cls):
    mock_client_cls.return_value.search.side_effect = RuntimeError("Tavily is down")

    result = researcher_node({"target_tickers": ["AAPL"]})

    assert "Tavily is down" in result["research_reports"]["AAPL"]


@patch("src.nodes.researcher.TavilyClient")
def test_researcher_handles_multiple_tickers_independently(mock_client_cls):
    mock_client_cls.return_value.search.side_effect = [
        {"results": [{"content": "Good news"}]},
        RuntimeError("rate limited"),
    ]

    result = researcher_node({"target_tickers": ["AAPL", "MSFT"]})

    assert result["research_reports"]["AAPL"] == "Good news"
    assert "rate limited" in result["research_reports"]["MSFT"]
