"""FR-008: the run_tool wrapper every MCP tool uses."""

from ytmcp.errors import InvalidInputError
from ytmcp.tooling import run_tool


def test_run_tool_success_adds_status_and_request_id():
    result = run_tool(lambda: {"summary": "ok"})
    assert result["status"] == "ok"
    assert len(result["request_id"]) == 12


def test_run_tool_keeps_a_custom_status():
    assert run_tool(lambda: {"status": "proposed"})["status"] == "proposed"


def test_run_tool_typed_error_has_code_next_action_and_request_id():
    def boom():
        raise InvalidInputError("bad id")

    result = run_tool(boom)
    assert result["status"] == "error"
    assert result["error"]["code"] == "INVALID_INPUT"
    assert result["error"]["next_action"]
    assert result["request_id"]


def test_run_tool_hides_unexpected_exception_details():
    def crash():
        raise RuntimeError("secret token ya29.abc should never leak")

    result = run_tool(crash)
    assert result["error"]["code"] == "INTERNAL_ERROR"
    assert "ya29" not in str(result)
