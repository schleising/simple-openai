import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from simple_openai.chat_manager import INCOMPLETE_TOOL_RESULT, ChatManager
from simple_openai.constants import CHAT_HISTORY_FILE, FUNCTION_CALL_OUTPUT_TYPE, FUNCTION_CALL_TYPE, MESSAGE_TYPE
from simple_openai.models import open_ai_models


def _function_call(call_id: str, name: str = "internet_search") -> open_ai_models.InputItem:
    return open_ai_models.InputItem(
        type=FUNCTION_CALL_TYPE,
        call_id=call_id,
        name=name,
        arguments='{"query": "test"}',
    )


def _function_output(call_id: str, output: str = "ok") -> open_ai_models.InputItem:
    return open_ai_models.InputItem(
        type=FUNCTION_CALL_OUTPUT_TYPE,
        call_id=call_id,
        output=output,
    )


def _user_message(content: str) -> open_ai_models.InputItem:
    return open_ai_models.InputItem(
        type=MESSAGE_TYPE,
        role="user",
        content=content,
        speaker="Stephen",
    )


def _assistant_message(content: str) -> open_ai_models.InputItem:
    return open_ai_models.InputItem(
        type=MESSAGE_TYPE,
        role="assistant",
        content=content,
        speaker="Botto",
    )


def _item_types(context: open_ai_models.ChatContext) -> list[str]:
    return [item.type or "" for item in context.input]


class ChatManagerToolHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.chat = ChatManager("You are a test assistant.")

    def test_unanswered_function_call_is_closed_before_next_user_message(self) -> None:
        self.chat.add_item(_function_call("call_1"))
        context = self.chat.add_item(_user_message("Hello...?"))

        self.assertEqual(
            _item_types(context),
            [FUNCTION_CALL_TYPE, FUNCTION_CALL_OUTPUT_TYPE, MESSAGE_TYPE],
        )
        self.assertEqual(context.input[1].call_id, "call_1")
        self.assertEqual(context.input[1].output, INCOMPLETE_TOOL_RESULT)
        self.assertEqual(context.input[2].content, "Stephen: Hello...?")

    def test_complete_tool_sequence_is_left_alone(self) -> None:
        self.chat.add_item(_function_call("call_1"))
        self.chat.add_item(_function_output("call_1", "search results"))
        self.chat.add_item(_assistant_message("Here you go"))

        context = self.chat.add_item(_user_message("Thanks"))
        self.assertEqual(
            _item_types(context),
            [
                FUNCTION_CALL_TYPE,
                FUNCTION_CALL_OUTPUT_TYPE,
                MESSAGE_TYPE,
                MESSAGE_TYPE,
            ],
        )
        self.assertEqual(context.input[1].output, "search results")

    def test_real_tool_result_can_follow_an_open_function_call(self) -> None:
        self.chat.add_item(_function_call("call_1"))
        context = self.chat.add_item(_function_output("call_1", "search results"))

        self.assertEqual(
            _item_types(context),
            [FUNCTION_CALL_TYPE, FUNCTION_CALL_OUTPUT_TYPE],
        )
        self.assertEqual(context.input[1].output, "search results")

    def test_missing_tool_result_is_inserted_before_later_user_message(self) -> None:
        self.chat.add_item(_function_call("call_1"))
        self.chat._chat_history.messages["default"].append(_user_message("Hello...?"))

        context = self.chat.add_item(_user_message("Are you there?"))
        self.assertEqual(
            _item_types(context),
            [
                FUNCTION_CALL_TYPE,
                FUNCTION_CALL_OUTPUT_TYPE,
                MESSAGE_TYPE,
                MESSAGE_TYPE,
            ],
        )
        self.assertEqual(context.input[1].call_id, "call_1")

    def test_partial_parallel_tool_results_are_completed(self) -> None:
        self.chat.add_items([_function_call("call_1"), _function_call("call_2")])
        self.chat.add_item(_function_output("call_1", "first result"))

        context = self.chat.add_item(_user_message("Hello...?"))
        self.assertEqual(
            _item_types(context),
            [
                FUNCTION_CALL_TYPE,
                FUNCTION_CALL_TYPE,
                FUNCTION_CALL_OUTPUT_TYPE,
                FUNCTION_CALL_OUTPUT_TYPE,
                MESSAGE_TYPE,
            ],
        )
        self.assertEqual(context.input[2].call_id, "call_1")
        self.assertEqual(context.input[3].call_id, "call_2")
        self.assertEqual(context.input[3].output, INCOMPLETE_TOOL_RESULT)

    def test_leading_orphaned_tool_results_are_removed(self) -> None:
        short_chat = ChatManager("You are a test assistant.", max_messages=2)
        short_chat.add_item(_function_call("call_1"))
        short_chat.add_item(_function_output("call_1"))
        short_chat.add_item(_user_message("next"))

        remaining = list(short_chat._chat_history.messages["default"])
        self.assertEqual([item.type for item in remaining], [MESSAGE_TYPE])

    def test_user_name_is_prefixed_in_api_input_but_not_the_local_transcript(self) -> None:
        self.chat.add_user_message("Where is Alaska?", name="Steve")
        self.chat.add_item(_assistant_message("In the far north."))

        context = self.chat._build_context("default", add_date_time=False)
        self.assertEqual(context.input[0].content, "Steve: Where is Alaska?")
        self.assertEqual(
            self.chat.get_chat(),
            "Steve: Where is Alaska?\nBotto: In the far north.",
        )

    def test_request_uses_explicit_cache_prefix_and_disables_storage(self) -> None:
        self.chat.add_user_message("Hello", name="Steve")
        request = self.chat.build_request(
            None,
            chat_id="default",
            add_date_time=False,
            allow_tool_calls=True,
        )

        self.assertEqual(request.instructions, "You are a test assistant.")
        self.assertEqual(request.text.verbosity, "high")
        self.assertEqual(request.prompt_cache_options.mode, "explicit")
        self.assertEqual(request.input[0].role, "developer")
        prefix = request.input[0].content
        self.assertIsInstance(prefix, list)
        assert isinstance(prefix, list)
        self.assertEqual(prefix[0].text, "You are a test assistant.")
        self.assertIsNotNone(prefix[0].prompt_cache_breakpoint)
        assert prefix[0].prompt_cache_breakpoint is not None
        self.assertEqual(prefix[0].prompt_cache_breakpoint.mode, "explicit")
        self.assertEqual(request.input[1].content, "Steve: Hello")
        self.assertFalse(request.store)
        self.assertEqual(request.reasoning.effort, "low")
        self.assertEqual(request.max_output_tokens, 4096)
        self.assertEqual(request.model, "meta/muse-glimmer-1.5")
        self.assertIsNone(request.tools)
        dumped = request.model_dump(exclude_none=True)
        self.assertEqual(dumped["instructions"], "You are a test assistant.")
        self.assertNotIn("include", dumped)
        self.assertNotIn("previous_response_id", dumped)
        self.assertNotIn("prompt_cache_key", dumped)
        self.assertEqual(
            dumped["text"], {"verbosity": "high", "format": {"type": "text"}}
        )
        self.assertEqual(dumped["prompt_cache_options"]["mode"], "explicit")
        self.assertEqual(dumped["prompt_cache_options"]["ttl"], "30m")
        self.assertNotIn("context", dumped["reasoning"])
        self.assertEqual(
            dumped["input"][0]["content"][0]["prompt_cache_breakpoint"]["mode"],
            "explicit",
        )

    def test_reasoning_items_are_replayed_to_the_api(self) -> None:
        self.chat.add_user_message("Hello", name="Steve")
        self.chat.add_item(
            open_ai_models.InputItem(
                type="reasoning",
                id="rs_1",
                encrypted_content="encrypted",
            )
        )
        self.chat.add_item(_assistant_message("Hi"))

        context = self.chat._build_context("default", add_date_time=False)
        self.assertEqual(_item_types(context), [MESSAGE_TYPE, "reasoning", MESSAGE_TYPE])
        reasoning = context.input[1]
        self.assertEqual(reasoning.id, "rs_1")
        self.assertEqual(getattr(reasoning, "encrypted_content", None), "encrypted")
        self.assertNotIn("reasoning", self.chat.get_chat())

    def test_stored_reasoning_items_are_kept_on_load(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            (storage_path / CHAT_HISTORY_FILE).write_text(
                json.dumps(
                    {
                        "messages": {
                            "default": [
                                {
                                    "type": MESSAGE_TYPE,
                                    "role": "user",
                                    "content": "Hello",
                                    "speaker": "Steve",
                                },
                                {
                                    "type": "reasoning",
                                    "id": "rs_1",
                                    "encrypted_content": "encrypted",
                                },
                                {
                                    "type": MESSAGE_TYPE,
                                    "role": "assistant",
                                    "content": "Hi",
                                    "speaker": "Botto",
                                },
                            ]
                        }
                    },
                    indent=2,
                )
            )

            chat = ChatManager("You are a test assistant.", storage_path=storage_path)
            context = chat._build_context("default", add_date_time=False)

            self.assertEqual(
                _item_types(context), [MESSAGE_TYPE, "reasoning", MESSAGE_TYPE]
            )
            saved = json.loads((storage_path / CHAT_HISTORY_FILE).read_text())
            self.assertEqual(
                [message["type"] for message in saved["messages"]["default"]],
                [MESSAGE_TYPE, "reasoning", MESSAGE_TYPE],
            )
            self.assertEqual(saved["messages"]["default"][1]["encrypted_content"], "encrypted")

    def test_broken_completions_history_is_converted_and_repaired_on_load(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = Path(temp_dir)
            (storage_path / CHAT_HISTORY_FILE).write_text(
                json.dumps(
                    {
                        "messages": {
                            "-417681459": [
                                {
                                    "role": "user",
                                    "content": "A top safety researcher at Anthropic has warned AI...",
                                    "name": "Stephen",
                                },
                                {
                                    "role": "assistant",
                                    "name": "Botto",
                                    "tool_calls": [
                                        {
                                            "id": "call_Yj6AZxSRdNNmju6S1r8Ja7Xy",
                                            "type": "function",
                                            "function": {
                                                "name": "internet_search",
                                                "arguments": '{"query": "test"}',
                                            },
                                        }
                                    ],
                                },
                                {
                                    "role": "user",
                                    "content": "Hello...?",
                                    "name": "Stephen",
                                },
                            ]
                        }
                    },
                    indent=2,
                )
            )

            ChatManager("You are a test assistant.", storage_path=storage_path)

            saved = json.loads((storage_path / CHAT_HISTORY_FILE).read_text())
            messages = saved["messages"]["-417681459"]
            self.assertEqual(
                [message["type"] for message in messages],
                [
                    MESSAGE_TYPE,
                    FUNCTION_CALL_TYPE,
                    FUNCTION_CALL_OUTPUT_TYPE,
                    MESSAGE_TYPE,
                ],
            )
            self.assertEqual(
                messages[2]["call_id"],
                "call_Yj6AZxSRdNNmju6S1r8Ja7Xy",
            )
            self.assertEqual(messages[2]["output"], INCOMPLETE_TOOL_RESULT)

    def test_date_time_is_prefixed_on_the_latest_user_message_not_instructions(self) -> None:
        self.chat.add_user_message("Yesterday", name="Steve")
        self.chat.add_item(_assistant_message("Ok"))
        self.chat.add_user_message("What day is it?", name="Steve")
        fixed = datetime(2026, 9, 20, 11, 0, tzinfo=ZoneInfo("UTC"))

        with patch("simple_openai.chat_manager.datetime") as mock_datetime:
            mock_datetime.now.return_value = fixed
            context = self.chat._build_context("default", add_date_time=True)
            stamped_at = mock_datetime.now.call_count

            self.assertEqual(context.instructions, "You are a test assistant.")
            self.assertEqual(context.input[0].content, "Steve: Yesterday")
            self.assertEqual(
                context.input[2].content,
                "The date and time is 2026-09-20T11:00:00+00:00 give answers in timezone UTC.\nSteve: What day is it?",
            )
            self.assertEqual(
                self.chat.get_chat(),
                "Steve: Yesterday\nBotto: Ok\nSteve: What day is it?",
            )

            mock_datetime.now.return_value = datetime(
                2026, 9, 20, 12, 30, tzinfo=ZoneInfo("UTC")
            )
            again = self.chat._build_context("default", add_date_time=True)
            self.assertEqual(again.input[2].content, context.input[2].content)
            self.assertEqual(mock_datetime.now.call_count, stamped_at)


if __name__ == "__main__":
    unittest.main()
