"""Tests for multi-endpoint OpenAILike routing and fallback."""

from unittest.mock import Mock, patch

from src.llm_client import OpenAILikeEndpoint, RoutedOpenAILike, build_routed_openailike


def make_response(text: str):
    return type("LLMResponse", (), {"text": text})()


class TestLlmClientRouting:
    """Pin endpoint ordering and fallback behavior without real network calls."""

    @patch("src.llm_client.OpenAILike")
    def test_instantiates_endpoints_in_priority_order(self, mock_openailike):
        first = Mock()
        second = Mock()
        first.complete.return_value = make_response("first ok")
        second.complete.return_value = make_response("second ok")
        mock_openailike.side_effect = [first, second]

        RoutedOpenAILike(
            api_key="test-key",
            endpoints=(
                OpenAILikeEndpoint(
                    name="backup",
                    api_base="https://backup.example.test/v1",
                    model_name="backup-model",
                    priority=10,
                ),
                OpenAILikeEndpoint(
                    name="primary",
                    api_base="https://primary.example.test/v1",
                    model_name="primary-model",
                    priority=100,
                ),
            ),
        )

        assert mock_openailike.call_args_list[0].kwargs["model"] == "primary-model"
        assert mock_openailike.call_args_list[1].kwargs["model"] == "backup-model"

    @patch("src.llm_client.OpenAILike")
    def test_complete_falls_back_to_second_endpoint_after_primary_exception(self, mock_openailike):
        primary = Mock()
        backup = Mock()
        primary.complete.side_effect = RuntimeError("primary failed")
        backup.complete.return_value = make_response("backup ok")
        mock_openailike.side_effect = [primary, backup]

        routed = RoutedOpenAILike(
            api_key="test-key",
            endpoints=(
                OpenAILikeEndpoint(
                    name="primary",
                    api_base="https://primary.example.test/v1",
                    model_name="primary-model",
                    priority=100,
                ),
                OpenAILikeEndpoint(
                    name="backup",
                    api_base="https://backup.example.test/v1",
                    model_name="backup-model",
                    priority=50,
                ),
            ),
        )

        result = routed.complete("health check")

        assert result == "backup ok"
        assert routed.selected_endpoint_name == "backup"
        assert primary.complete.call_count == 1
        assert backup.complete.call_count == 1

    @patch("src.llm_client.OpenAILike")
    def test_status_callback_receives_attempt_events(self, mock_openailike):
        events = []
        primary = Mock()
        backup = Mock()
        primary.complete.side_effect = RuntimeError("primary failed")
        backup.complete.return_value = make_response("backup ok")
        mock_openailike.side_effect = [primary, backup]

        routed = RoutedOpenAILike(
            api_key="test-key",
            endpoints=(
                OpenAILikeEndpoint(
                    name="primary",
                    api_base="https://primary.example.test/v1",
                    model_name="primary-model",
                    priority=100,
                ),
                OpenAILikeEndpoint(
                    name="backup",
                    api_base="https://backup.example.test/v1",
                    model_name="backup-model",
                    priority=50,
                ),
            ),
            status_callback=events.append,
        )

        result = routed.complete("health check")

        assert result == "backup ok"
        event_types = [event["type"] for event in events]
        assert event_types == [
            "llm_route_attempt_started",
            "llm_route_attempt_finished",
            "llm_route_attempt_started",
            "llm_route_attempt_finished",
        ]
        assert events[1]["status"] == "exception"
        assert events[3]["status"] == "success"

    @patch("src.llm_client.OpenAILike")
    def test_complete_with_validation_skips_invalid_route_and_uses_backup(self, mock_openailike):
        primary = Mock()
        backup = Mock()
        primary.complete.return_value = make_response("not valid json")
        backup.complete.return_value = make_response(
            '{"field":"risk_level","mapping":{"1":"低危","2":"中危"}}'
        )
        mock_openailike.side_effect = [primary, backup]

        routed = RoutedOpenAILike(
            api_key="test-key",
            endpoints=(
                OpenAILikeEndpoint(
                    name="primary",
                    api_base="https://primary.example.test/v1",
                    model_name="primary-model",
                    priority=100,
                ),
                OpenAILikeEndpoint(
                    name="backup",
                    api_base="https://backup.example.test/v1",
                    model_name="backup-model",
                    priority=50,
                ),
            ),
        )

        result = routed.complete_with_validation(
            "prompt",
            validator=lambda text: text.startswith("{") and "mapping" in text,
        )

        assert result is not None
        assert result.startswith("{")
        assert routed.selected_endpoint_name == "backup"
        assert primary.complete.call_count == 1
        assert backup.complete.call_count == 1

    def test_build_routed_openailike_returns_none_without_api_key(self):
        assert build_routed_openailike(api_key="   ") is None

    @patch("src.llm_client.OpenAILike")
    def test_endpoint_specific_api_key_env_is_resolved_and_history_is_recorded(self, mock_openailike, monkeypatch):
        monkeypatch.setenv("ENU_LLM_API_KEY_PRIMARY", "primary-key")
        monkeypatch.setenv("ENU_LLM_API_KEY_BACKUP", "backup-key")

        primary = Mock()
        backup = Mock()
        primary.complete.side_effect = RuntimeError("primary failed")
        backup.complete.return_value = make_response("backup ok")
        mock_openailike.side_effect = [primary, backup]

        routed = RoutedOpenAILike(
            api_key="shared-key",
            endpoints=(
                OpenAILikeEndpoint(
                    name="primary",
                    api_base="https://primary.example.test/v1",
                    model_name="primary-model",
                    api_key_env_var="ENU_LLM_API_KEY_PRIMARY",
                    priority=100,
                ),
                OpenAILikeEndpoint(
                    name="backup",
                    api_base="https://backup.example.test/v1",
                    model_name="backup-model",
                    api_key_env_var="ENU_LLM_API_KEY_BACKUP",
                    priority=50,
                ),
            ),
        )

        result = routed.complete("health check")

        assert result == "backup ok"
        assert routed.selected_endpoint_name == "backup"
        assert routed.route_attempt_history[-1]["status"] == "success"
        assert any(item["status"] == "exception" for item in routed.route_attempt_history)
        assert primary.complete.call_count == 1
        assert backup.complete.call_count == 1
