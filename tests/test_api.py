from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from src.api import app, verify_supabase_jwt

AUTH_ENDPOINTS = [
    ("POST", "/trigger/premarket", {"thread_id": "t1", "budget": 100}),
    ("POST", "/trigger/execute", {"thread_id": "t1", "action": "ACK"}),
    ("POST", "/trigger/eod", {"thread_id": "t1"}),
    ("POST", "/trigger/refiner", {"thread_id": "t1"}),
    ("POST", "/trigger/sell-all", None),
    ("POST", "/apply-instructions", {"thread_id": "t1"}),
    ("GET", "/status/t1", None),
    ("GET", "/portfolio", None),
]


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def authed_client():
    app.dependency_overrides[verify_supabase_jwt] = lambda: {"user_id": "test-user"}
    yield TestClient(app)
    app.dependency_overrides.pop(verify_supabase_jwt, None)


@pytest.mark.parametrize("method,path,body", AUTH_ENDPOINTS)
def test_endpoints_require_auth(client, method, path, body):
    response = client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing or invalid Authorization header"


def test_verify_supabase_jwt_rejects_malformed_header():
    with pytest.raises(HTTPException) as exc_info:
        verify_supabase_jwt(authorization="NotBearer abc")
    assert exc_info.value.status_code == 401


@patch("src.api.settings")
def test_verify_supabase_jwt_rejects_invalid_token(mock_settings):
    mock_supabase = MagicMock()
    mock_supabase.auth.get_user.side_effect = RuntimeError("invalid token")
    mock_settings._get_supabase_client.return_value = mock_supabase

    with pytest.raises(HTTPException) as exc_info:
        verify_supabase_jwt(authorization="Bearer bad-token")
    assert exc_info.value.status_code == 401
    assert "Invalid token" in exc_info.value.detail


@patch("src.api.settings")
def test_verify_supabase_jwt_accepts_valid_token(mock_settings):
    mock_supabase = MagicMock()
    mock_user_response = MagicMock()
    mock_user_response.user.id = "user-42"
    mock_supabase.auth.get_user.return_value = mock_user_response
    mock_settings._get_supabase_client.return_value = mock_supabase

    result = verify_supabase_jwt(authorization="Bearer good-token")
    assert result == {"user_id": "user-42"}


def _fake_conn_ctx(checkpointer):
    class _Ctx:
        async def __aenter__(self):
            return checkpointer

        async def __aexit__(self, *exc):
            return False

    return _Ctx()


def _mock_settings_with_no_agent_instructions(mock_settings):
    """Wire src.api.settings so the agent_instructions lookup returns no rows,
    without ever attempting a real Supabase network call."""
    mock_supabase = MagicMock()
    mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
    mock_settings._get_supabase_client.return_value = mock_supabase
    mock_settings.DATABASE_URL = "postgresql://test"


@patch("src.api.settings")
@patch("src.api.AsyncPostgresSaver")
@patch("src.api.get_compiled_graph")
def test_trigger_premarket_happy_path(mock_get_graph, mock_saver_cls, mock_settings, authed_client):
    _mock_settings_with_no_agent_instructions(mock_settings)
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    mock_graph = MagicMock()
    mock_graph.ainvoke = AsyncMock(
        return_value={
            "daily_summary": "# Briefing",
            "proposed_trades": [{"ticker": "AAPL", "action": "BUY"}],
            "portfolio_report": "## Portfolio",
        }
    )
    mock_get_graph.return_value = mock_graph

    response = authed_client.post("/trigger/premarket", json={"thread_id": "t1", "budget": 100})

    assert response.status_code == 200
    body = response.json()
    assert body["daily_summary"] == "# Briefing"
    assert body["proposed_trades"] == [{"ticker": "AAPL", "action": "BUY"}]


@patch("src.api.settings")
@patch("src.api.AsyncPostgresSaver")
@patch("src.api.get_compiled_graph")
def test_trigger_premarket_surfaces_graph_error_as_500(
    mock_get_graph, mock_saver_cls, mock_settings, authed_client
):
    _mock_settings_with_no_agent_instructions(mock_settings)
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    mock_graph = MagicMock()
    mock_graph.ainvoke = AsyncMock(side_effect=RuntimeError("graph exploded"))
    mock_get_graph.return_value = mock_graph

    response = authed_client.post("/trigger/premarket", json={"thread_id": "t1", "budget": 100})

    assert response.status_code == 500
    assert "graph exploded" in response.json()["detail"]


def test_trigger_execute_rejects_invalid_action(authed_client):
    response = authed_client.post("/trigger/execute", json={"thread_id": "t1", "action": "MAYBE"})
    assert response.status_code == 400


@patch("src.api.AsyncPostgresSaver")
@patch("src.api.get_compiled_graph")
def test_trigger_execute_ack_resumes_graph(mock_get_graph, mock_saver_cls, authed_client):
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    mock_graph = MagicMock()
    mock_graph.ainvoke = AsyncMock(return_value={"execution_status": {"AAPL": "SUCCESS"}})
    mock_get_graph.return_value = mock_graph

    response = authed_client.post("/trigger/execute", json={"thread_id": "t1", "action": "ack"})

    assert response.status_code == 200
    assert response.json()["execution_status"] == {"AAPL": "SUCCESS"}
    mock_graph.ainvoke.assert_awaited_once()


@patch("src.api.AsyncPostgresSaver")
@patch("src.api.get_compiled_graph")
def test_trigger_execute_nack_marks_rejected_without_invoking_graph(
    mock_get_graph, mock_saver_cls, authed_client
):
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_checkpointer.aget_tuple = AsyncMock(return_value=None)
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    mock_graph = MagicMock()
    mock_graph.aupdate_state = AsyncMock()
    mock_get_graph.return_value = mock_graph

    response = authed_client.post("/trigger/execute", json={"thread_id": "t1", "action": "NACK"})

    assert response.status_code == 200
    assert response.json()["execution_status"] == {
        "__rejected__": "User rejected proposed trades via NACK"
    }
    mock_graph.ainvoke.assert_not_called()
    mock_graph.aupdate_state.assert_awaited_once()


@patch("src.api.AsyncPostgresSaver")
def test_status_returns_404_when_no_checkpoint(mock_saver_cls, authed_client):
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_checkpointer.aget_tuple = AsyncMock(return_value=None)
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    response = authed_client.get("/status/t1")

    assert response.status_code == 404


@patch("src.api.AsyncPostgresSaver")
def test_status_returns_persisted_state(mock_saver_cls, authed_client):
    mock_checkpoint_tuple = MagicMock()
    mock_checkpoint_tuple.checkpoint = {
        "channel_values": {
            "proposed_trades": [{"ticker": "AAPL", "action": "BUY"}],
            "daily_summary": "summary",
            "execution_status": {"AAPL": "SUCCESS"},
        }
    }
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_checkpointer.aget_tuple = AsyncMock(return_value=mock_checkpoint_tuple)
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    response = authed_client.get("/status/t1")

    assert response.status_code == 200
    body = response.json()
    assert body["proposed_trades"] == [{"ticker": "AAPL", "action": "BUY"}]
    assert body["daily_summary"] == "summary"


@patch("src.api.TradingClient")
def test_trigger_sell_all_submits_orders_for_all_positions(mock_client_cls, authed_client):
    position = MagicMock()
    position.symbol = "AAPL"
    position.qty = "10"
    mock_client_cls.return_value.get_all_positions.return_value = [position]

    order = MagicMock()
    order.id = "order-1"
    mock_client_cls.return_value.submit_order.return_value = order

    response = authed_client.post("/trigger/sell-all")

    assert response.status_code == 200
    body = response.json()
    assert body["sold"] == [{"symbol": "AAPL", "qty": "10", "order_id": "order-1"}]
    assert body["errors"] == []


@patch("src.api.TradingClient")
def test_trigger_sell_all_reports_per_position_errors(mock_client_cls, authed_client):
    position = MagicMock()
    position.symbol = "AAPL"
    position.qty = "10"
    mock_client_cls.return_value.get_all_positions.return_value = [position]
    mock_client_cls.return_value.submit_order.side_effect = RuntimeError("market closed")

    response = authed_client.post("/trigger/sell-all")

    assert response.status_code == 200
    body = response.json()
    assert body["sold"] == []
    assert body["errors"] == [{"symbol": "AAPL", "error": "market closed"}]


@patch("src.api.AsyncPostgresSaver")
def test_apply_instructions_persists_refinement_suggestions(mock_saver_cls, authed_client):
    mock_checkpoint_tuple = MagicMock()
    mock_checkpoint_tuple.checkpoint = {
        "channel_values": {"refinement_suggestions": "Reduce risk."}
    }
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_checkpointer.aget_tuple = AsyncMock(return_value=mock_checkpoint_tuple)
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    with patch("src.api.settings") as mock_settings:
        mock_supabase = MagicMock()
        mock_settings._get_supabase_client.return_value = mock_supabase
        mock_settings.DATABASE_URL = "postgresql://test"

        response = authed_client.post("/apply-instructions", json={"thread_id": "t1"})

    assert response.status_code == 200
    assert response.json() == {"applied": True, "instructions": "Reduce risk."}


@patch("src.api.AsyncPostgresSaver")
def test_apply_instructions_404_when_thread_missing(mock_saver_cls, authed_client):
    mock_checkpointer = MagicMock()
    mock_checkpointer.setup = AsyncMock()
    mock_checkpointer.aget_tuple = AsyncMock(return_value=None)
    mock_saver_cls.from_conn_string.return_value = _fake_conn_ctx(mock_checkpointer)

    response = authed_client.post("/apply-instructions", json={"thread_id": "t1"})

    assert response.status_code == 404
