"""Tests for the agent module with mocked Anthropic client."""

from unittest.mock import patch, MagicMock
from src.agent import ask, AgentResponse


def _make_text_block(text):
    """Create a mock text content block."""
    block = MagicMock()
    block.type = "text"
    block.text = text
    return block


def _make_tool_use_block(tool_id, name, query):
    """Create a mock tool_use content block."""
    block = MagicMock()
    block.type = "tool_use"
    block.id = tool_id
    block.name = name
    block.input = {"query": query}
    # tool_use blocks don't have .text
    del block.text
    return block


def _make_response(content_blocks, stop_reason):
    """Create a mock API response."""
    response = MagicMock()
    response.content = content_blocks
    response.stop_reason = stop_reason
    return response


class TestAsk:
    @patch("src.agent.search_wikipedia")
    @patch("src.agent.anthropic.Anthropic")
    def test_single_search_then_answer(self, mock_anthropic_cls, mock_search):
        """Test a simple flow: one tool call, then a final answer."""
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client

        # First call: Claude wants to search
        tool_block = _make_tool_use_block("tool_1", "search_wikipedia", "France capital")
        response1 = _make_response([tool_block], "tool_use")

        # Second call: Claude gives final answer
        text_block = _make_text_block("The capital of France is Paris.")
        response2 = _make_response([text_block], "end_turn")

        mock_client.messages.create.side_effect = [response1, response2]
        mock_search.return_value = "## France\nFrance is a country... Paris is the capital."

        result = ask("What is the capital of France?")

        assert isinstance(result, AgentResponse)
        assert "Paris" in result.answer
        assert len(result.searches) == 1
        assert result.searches[0]["query"] == "France capital"

    @patch("src.agent.search_wikipedia")
    @patch("src.agent.anthropic.Anthropic")
    def test_multiple_searches_across_turns(self, mock_anthropic_cls, mock_search):
        """Test multiple sequential searches across turns."""
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client

        # Turn 1: search Tokyo
        tool1 = _make_tool_use_block("t1", "search_wikipedia", "Tokyo population")
        resp1 = _make_response([tool1], "tool_use")

        # Turn 2: search NYC
        tool2 = _make_tool_use_block("t2", "search_wikipedia", "New York City population")
        resp2 = _make_response([tool2], "tool_use")

        # Turn 3: final answer
        text = _make_text_block("Tokyo has more people than NYC.")
        resp3 = _make_response([text], "end_turn")

        mock_client.messages.create.side_effect = [resp1, resp2, resp3]
        mock_search.return_value = "## City\nPopulation info."

        result = ask("Compare populations of Tokyo and NYC")

        assert len(result.searches) == 2
        assert result.searches[0]["query"] == "Tokyo population"
        assert result.searches[1]["query"] == "New York City population"

    @patch("src.agent.search_wikipedia")
    @patch("src.agent.anthropic.Anthropic")
    def test_parallel_tool_calls_in_one_turn(self, mock_anthropic_cls, mock_search):
        """Test that multiple tool calls in a single turn are all executed."""
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client

        # Turn 1: two tool calls in parallel
        tool1 = _make_tool_use_block("t1", "search_wikipedia", "Python language")
        tool2 = _make_tool_use_block("t2", "search_wikipedia", "Rust language")
        resp1 = _make_response([tool1, tool2], "tool_use")

        # Turn 2: final answer
        text = _make_text_block("Both are programming languages.")
        resp2 = _make_response([text], "end_turn")

        mock_client.messages.create.side_effect = [resp1, resp2]
        mock_search.return_value = "## Language\nInfo."

        result = ask("Compare Python and Rust")

        assert len(result.searches) == 2
        assert mock_search.call_count == 2

    @patch("src.agent.search_wikipedia")
    @patch("src.agent.anthropic.Anthropic")
    def test_no_search_direct_answer(self, mock_anthropic_cls, mock_search):
        """Test that the agent can answer directly without searching."""
        mock_client = MagicMock()
        mock_anthropic_cls.return_value = mock_client

        text = _make_text_block("2 + 2 = 4.")
        resp = _make_response([text], "end_turn")

        mock_client.messages.create.side_effect = [resp]

        result = ask("What is 2 + 2?")

        assert "4" in result.answer
        assert len(result.searches) == 0
        mock_search.assert_not_called()

    def test_agent_response_dataclass(self):
        """Test AgentResponse dataclass."""
        resp = AgentResponse(answer="test", searches=[{"query": "q", "result": "r"}])
        assert resp.answer == "test"
        assert len(resp.searches) == 1

        resp2 = AgentResponse(answer="empty")
        assert resp2.searches == []
