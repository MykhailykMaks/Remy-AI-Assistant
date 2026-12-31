import json
import os
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "12345:test")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://localhost/remy")

from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import SendMessage

from app.bot.handlers import start, text, voice
from app.core import database
from app.services.ai_service import AIService
from app.services.neuron_service import NeuronService
from app.services.user_service import UserService


USER = {"id": "00000000-0000-4000-8000-000000000003", "plan": "free"}
NOTE_ID = "00000000-0000-4000-8000-000000000004"


def message(**kwargs):
    return SimpleNamespace(
        message_id=12,
        chat=SimpleNamespace(id=123),
        bot=SimpleNamespace(id=456, send_chat_action=AsyncMock()),
        answer=AsyncMock(),
        answer_voice=AsyncMock(),
        **kwargs,
    )


def tool_call(content="купити батарейки", title="Покупки"):
    return {
        "id": "call_note",
        "function": {
            "name": "create_note",
            "arguments": json.dumps({"title": title, "content": content}),
        },
    }


def completion(*calls, content=None):
    return {
        "choices": [{
            "finish_reason": "tool_calls" if calls else "stop",
            "message": {"content": content, "tool_calls": list(calls)},
        }],
    }


class TelegramRepliesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.note_lookup = AsyncMock(return_value=None)
        self.voice_attempt = AsyncMock(return_value=True)
        patches = [
            patch.object(database, "fetchrow", self.note_lookup),
            patch.object(UserService, "consume_voice_attempt", self.voice_attempt, create=True),
        ]
        for dependency in patches:
            dependency.start()
            self.addCleanup(dependency.stop)

    async def test_saved_voice_note_replay_needs_no_budget_or_whisper(self):
        incoming = message(voice=SimpleNamespace(file_id="voice"), audio=None)
        self.note_lookup.return_value = {"content": "_батарейки_"}
        transport = SimpleNamespace(get_file=AsyncMock())
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=False)),
            patch.object(NeuronService, "apply_daily_bonus_if_needed", AsyncMock(return_value=0)) as balance,
            patch.object(voice.WhisperService, "transcribe", AsyncMock()) as transcribe,
        ):
            await voice.handle_voice(incoming, transport, USER)
        self.assertIn("_батарейки_", incoming.answer.await_args.args[0])
        self.assertIsNone(incoming.answer.await_args.kwargs["parse_mode"])
        balance.assert_not_awaited()
        transport.get_file.assert_not_awaited()
        transcribe.assert_not_awaited()
        self.voice_attempt.assert_not_awaited()

    async def test_voice_daily_cap_applies_before_paid_transcription(self):
        incoming = message(voice=SimpleNamespace(file_id="voice"), audio=None)
        progress = SimpleNamespace(edit_text=AsyncMock())
        incoming.answer.return_value = progress
        self.voice_attempt.return_value = False
        transport = SimpleNamespace(
            get_file=AsyncMock(return_value=SimpleNamespace(file_path="voice.oga")),
            download_file=AsyncMock(return_value=BytesIO(b"audio")),
        )
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=True)),
            patch.object(NeuronService, "apply_daily_bonus_if_needed", AsyncMock(return_value=100)),
            patch.object(voice.WhisperService, "transcribe", AsyncMock()) as transcribe,
        ):
            await voice.handle_voice(incoming, transport, USER)
        self.voice_attempt.assert_awaited_once_with(USER["id"])
        transcribe.assert_not_awaited()
        self.assertIn("ліміту розшифрувань", progress.edit_text.await_args.args[0])

    async def test_text_note_receipt_preserves_markup_as_literal_content(self):
        incoming = message(text="Запиши: _батарейки_")
        with patch.object(AIService, "ask", AsyncMock(return_value=("✅ Нотатку збережено.\n_батарейки_", 5))):
            await text.handle_text(incoming, USER)
        self.assertIsNone(incoming.answer.await_args.kwargs["parse_mode"])

    async def test_text_uses_neurons_even_when_legacy_limit_is_exhausted(self):
        incoming = message(text="Поясни, що таке кеш")
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=False)) as legacy,
            patch.object(AIService, "ask", AsyncMock(return_value=("Кеш — копія даних.", 1))) as ask,
            patch.object(AIService, "synthesize_voice", AsyncMock(return_value=None)),
        ):
            await text.handle_text(incoming, USER)
        legacy.assert_not_awaited()
        self.assertEqual(ask.await_args.kwargs["user_message"], incoming.text)
        self.assertIn("копія даних", incoming.answer.await_args.args[0])

    async def test_text_ignores_whitespace_before_using_model(self):
        incoming = message(text="  \t ")
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=True)),
            patch.object(AIService, "ask", AsyncMock(return_value=("Немає запиту", 1))) as ask,
        ):
            await text.handle_text(incoming, USER)
        ask.assert_not_awaited()

    async def test_voice_transcript_with_markup_reaches_same_request_path(self):
        incoming = message(voice=SimpleNamespace(file_id="voice"), audio=None)
        progress = SimpleNamespace(edit_text=AsyncMock())
        incoming.answer.return_value = progress
        transport = SimpleNamespace(
            get_file=AsyncMock(return_value=SimpleNamespace(file_path="voice.oga")),
            download_file=AsyncMock(return_value=BytesIO(b"ogg")),
        )
        transcript = "Поясни x_y * [ тест"
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=True)) as legacy,
            patch.object(NeuronService, "apply_daily_bonus_if_needed", AsyncMock(return_value=100)),
            patch.object(voice.WhisperService, "transcribe", AsyncMock(return_value=transcript)),
            patch.object(AIService, "ask", AsyncMock(return_value=("Відповідь", 1))) as ask,
        ):
            await voice.handle_voice(incoming, transport, USER)
        legacy.assert_not_awaited()
        self.assertEqual(ask.await_args.kwargs["user_message"], transcript)
        self.assertIn("Відповідь", progress.edit_text.await_args.args[0])
        self.assertIsNone(progress.edit_text.await_args.kwargs["parse_mode"])

    async def test_voice_with_zero_neurons_does_not_call_whisper(self):
        incoming = message(voice=SimpleNamespace(file_id="voice"), audio=None)
        transport = SimpleNamespace(get_file=AsyncMock())
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=True)),
            patch.object(NeuronService, "apply_daily_bonus_if_needed", AsyncMock(return_value=0)),
            patch.object(voice.WhisperService, "transcribe", AsyncMock()) as transcribe,
        ):
            await voice.handle_voice(incoming, transport, USER)
        transport.get_file.assert_not_awaited()
        transcribe.assert_not_awaited()
        self.assertIn("Нейрони", incoming.answer.await_args.args[0])

    async def test_provider_or_storage_error_gets_a_retry_message(self):
        incoming = message(text="Що таке кеш?")
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=True)),
            patch.object(AIService, "ask", AsyncMock(side_effect=RuntimeError("test detail"))),
        ):
            await text.handle_text(incoming, USER)
        self.assertIn("Спробуй", incoming.answer.await_args.args[0])
        self.assertNotIn("test detail", incoming.answer.await_args.args[0])

    async def test_markdown_fallback_retries_only_the_failed_chunk_as_plain_text(self):
        incoming = message(text="Що таке кеш?")
        reply = "a" * 4000 + "\n\ninvalid *"
        bad_markdown = TelegramBadRequest(
            method=SendMessage(chat_id=123, text="invalid *"),
            message="Bad Request: can't parse entities",
        )
        incoming.answer.side_effect = [None, bad_markdown, None]
        with (
            patch.object(UserService, "check_and_decrement_limit", AsyncMock(return_value=True)),
            patch.object(AIService, "ask", AsyncMock(return_value=(reply, 1))),
            patch.object(AIService, "synthesize_voice", AsyncMock(return_value=None)),
        ):
            await text.handle_text(incoming, USER)
        answers = incoming.answer.await_args_list
        self.assertEqual([call.args[0] for call in answers], ["a" * 4000, "invalid *", "invalid *"])
        self.assertIsNone(answers[-1].kwargs["parse_mode"])

    async def test_limits_displays_neuron_balance_with_legacy_json_fields(self):
        incoming = message()
        with patch.object(NeuronService, "apply_daily_bonus_if_needed", AsyncMock(return_value=87)):
            await start.cmd_limits(incoming, {**USER, "mini_limits": '{"used_today":50}'})
        self.assertIn("87", incoming.answer.await_args.args[0])


class NoteRepliesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.note = {"title": "Покупки", "content": "купити батарейки"}
        self.fetchrow = AsyncMock(side_effect=[None, self.note])
        self.spend = AsyncMock(return_value=5)
        self.model = AsyncMock(return_value=SimpleNamespace(
            status_code=200, json=lambda: completion(tool_call())
        ))
        patches = [
            patch.object(database, "fetchrow", self.fetchrow),
            patch.object(NeuronService, "apply_daily_bonus_if_needed", AsyncMock(return_value=100)),
            patch.object(NeuronService, "can_afford", AsyncMock(return_value=True)),
            patch.object(NeuronService, "spend", self.spend),
            patch.object(AIService, "get_history", AsyncMock(return_value=[])),
            patch.object(AIService, "save_message", AsyncMock()),
            patch("app.services.ai.quota.reserve", AsyncMock(side_effect=lambda model, *_: (model, None))),
            patch("httpx.AsyncClient.post", self.model),
        ]
        for dependency in patches:
            dependency.start()
            self.addCleanup(dependency.stop)

    async def ask_for_note(self):
        return await AIService.ask(USER, "Мені потрібна нотатка, щоб купити батарейки", note_request_id=NOTE_ID)

    async def test_explicit_note_command_does_not_ask_model_to_confirm_the_write(self):
        self.model.return_value.json = lambda: completion(content="Записано!")
        reply, cost = await AIService.ask(USER, "Запиши: купити батарейки", note_request_id=NOTE_ID)
        self.assertIn("купити батарейки", reply)
        self.assertEqual(cost, 5)
        self.model.assert_not_awaited()
        self.assertEqual(
            self.fetchrow.await_args.args[1:],
            (NOTE_ID, USER["id"], "купити батарейки", "купити батарейки"),
        )

    async def test_blank_explicit_note_keeps_the_clarification_in_chat_history(self):
        self.fetchrow.side_effect = [None]
        reply, cost = await AIService.ask(USER, "Запиши:", note_request_id=NOTE_ID)
        self.assertIn("Що саме записати", reply)
        self.assertEqual(cost, 0)
        self.assertEqual(
            [call.args[1:3] for call in AIService.save_message.await_args_list],
            [("user", "Запиши:"), ("assistant", reply)],
        )
        self.model.assert_not_awaited()
        self.spend.assert_not_awaited()

    async def test_spoken_note_without_content_asks_before_writing(self):
        self.fetchrow.side_effect = [None]
        reply, cost = await AIService.ask(USER, "Запиши нотатку.", note_request_id=NOTE_ID)
        self.assertIn("Що саме записати", reply)
        self.assertEqual(cost, 0)
        self.model.assert_not_awaited()
        self.spend.assert_not_awaited()

    async def test_mini_app_model_reply_missing_content_is_not_billable(self):
        self.model.return_value.json = lambda: completion()
        with self.assertRaisesRegex(RuntimeError, "empty reply"):
            await AIService.ask(USER, "Що таке кеш?")
        self.spend.assert_not_awaited()

    async def test_success_confirms_saved_content_without_calling_model_again(self):
        reply, cost = await self.ask_for_note()
        self.assertIn("збережено", reply)
        self.assertIn("купити батарейки", reply)
        self.assertEqual(cost, 5)
        self.model.assert_awaited_once()
        self.spend.assert_awaited_once()
        self.assertEqual(self.fetchrow.await_args.args[1:3], (NOTE_ID, USER["id"]))

    async def test_storage_failure_cannot_be_overridden_by_model(self):
        self.fetchrow.side_effect = [None, RuntimeError("private DB detail")]
        reply, cost = await self.ask_for_note()
        self.assertIn("Не вдалося зберегти", reply)
        self.assertNotIn("private DB detail", reply)
        self.assertEqual(cost, 0)
        self.model.assert_awaited_once()
        self.spend.assert_not_awaited()

    async def test_replayed_message_returns_saved_note_with_no_additional_charge(self):
        self.fetchrow.side_effect = [self.note]
        reply, cost = await self.ask_for_note()
        self.assertIn("купити батарейки", reply)
        self.assertEqual(cost, 0)
        self.model.assert_not_awaited()
        self.spend.assert_not_awaited()

    async def test_concurrent_insert_conflict_uses_the_existing_note(self):
        self.fetchrow.side_effect = [None, None, self.note]
        reply, cost = await self.ask_for_note()
        self.assertIn("купити батарейки", reply)
        self.assertEqual(cost, 0)
        self.spend.assert_not_awaited()

    async def test_saved_note_is_confirmed_if_charging_fails(self):
        self.spend.side_effect = RuntimeError("charge failed")
        reply, cost = await self.ask_for_note()
        self.assertIn("збережено", reply)
        self.assertEqual(cost, 0)

    async def test_missing_content_prompts_for_clarification_without_inserting(self):
        self.fetchrow.side_effect = [None]
        self.model.return_value.json = lambda: completion(tool_call(content=" "))
        reply, cost = await self.ask_for_note()
        self.assertIn("Що саме записати", reply)
        self.assertEqual(cost, 0)
        self.fetchrow.assert_awaited_once()
        self.spend.assert_not_awaited()

