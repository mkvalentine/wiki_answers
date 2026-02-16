"""Tests for the Wikipedia search module."""

import json
import urllib.request
from unittest.mock import patch, MagicMock

import pytest

from src.wikipedia import search_wikipedia


def _wiki_api_reachable():
    """Check if the Wikipedia API is reachable."""
    try:
        req = urllib.request.Request(
            "https://en.wikipedia.org/w/api.php?action=query&meta=siteinfo&format=json",
            headers={"User-Agent": "WikiQABot/1.0"},
        )
        urllib.request.urlopen(req, timeout=5)
        return True
    except Exception:
        return False


skip_no_network = pytest.mark.skipif(
    not _wiki_api_reachable(), reason="Wikipedia API not reachable"
)


@skip_no_network
class TestSearchWikipediaLive:
    """Integration tests against the live Wikipedia API."""

    def test_returns_results_for_known_topic(self):
        result = search_wikipedia("Python programming language")
        assert "Python" in result
        assert "##" in result  # Should have formatted headers

    def test_returns_results_for_simple_query(self):
        result = search_wikipedia("Albert Einstein")
        assert "Einstein" in result

    def test_no_results_for_gibberish(self):
        result = search_wikipedia("xyzzyzzqwkjhgf12345nonsense")
        assert "No results found" in result or "##" in result


class TestSearchWikipediaMocked:
    """Unit tests with mocked HTTP responses."""

    def _mock_urlopen(self, responses):
        """Create a mock for urllib.request.urlopen that returns given responses in order."""
        mock_responses = []
        for data in responses:
            mock_resp = MagicMock()
            mock_resp.read.return_value = json.dumps(data).encode()
            mock_resp.__enter__ = lambda s: s
            mock_resp.__exit__ = MagicMock(return_value=False)
            mock_responses.append(mock_resp)
        return mock_responses

    @patch("src.wikipedia.urllib.request.urlopen")
    def test_formats_results_correctly(self, mock_urlopen):
        search_response = {
            "query": {
                "search": [
                    {"title": "Test Article"},
                ]
            }
        }
        extract_response = {
            "query": {
                "pages": {
                    "123": {
                        "title": "Test Article",
                        "extract": "This is the extract text.",
                    }
                }
            }
        }
        mock_urlopen.side_effect = self._mock_urlopen(
            [search_response, extract_response]
        )

        result = search_wikipedia("test")
        assert "## Test Article" in result
        assert "This is the extract text." in result

    @patch("src.wikipedia.urllib.request.urlopen")
    def test_empty_search_results(self, mock_urlopen):
        search_response = {"query": {"search": []}}
        mock_urlopen.side_effect = self._mock_urlopen([search_response])

        result = search_wikipedia("nothing")
        assert "No results found" in result

    @patch("src.wikipedia.urllib.request.urlopen")
    def test_network_error_returns_error_string(self, mock_urlopen):
        mock_urlopen.side_effect = Exception("Connection timeout")

        result = search_wikipedia("test")
        assert "Error" in result
        assert "Connection timeout" in result

    @patch("src.wikipedia.urllib.request.urlopen")
    def test_multiple_results(self, mock_urlopen):
        search_response = {
            "query": {
                "search": [
                    {"title": "Article A"},
                    {"title": "Article B"},
                ]
            }
        }
        extract_response = {
            "query": {
                "pages": {
                    "1": {"title": "Article A", "extract": "Extract A."},
                    "2": {"title": "Article B", "extract": "Extract B."},
                }
            }
        }
        mock_urlopen.side_effect = self._mock_urlopen(
            [search_response, extract_response]
        )

        result = search_wikipedia("test")
        assert "## Article A" in result
        assert "## Article B" in result
        assert "Extract A." in result
        assert "Extract B." in result
