"""Synthetic responses only. No credentials, network or production database."""
import os
import ssl
import unittest
from datetime import date
from unittest.mock import AsyncMock, patch

import httpx

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "12345:test")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://localhost/remy")

from app.core import database as db, openai_config as config
from app.core.config import settings
from app.services.ai import llm, quota
from app.services.ai.whisper import WhisperService
from app.services.ai_service import AIService
from app.services.complexity_classifier import classify_complexity, get_model
from app.services.memory_extractor import extract_and_save
from app.services.neuron_service import NeuronService

TODAY = date(2026, 4, 1)
MESSAGES = [{"role": "user", "content": "Hello"}]


def response(content="Test", total=52, calls=None):
    return httpx.Response(200, json={
        "usage": {"total_tokens": total},
        "choices": [{
            "finish_reason": "tool_calls" if calls else "stop",
            "message": {"role": "assistant", "content": content, "tool_calls": calls},
        }],
    })


class OpenAITest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.object(settings, "OPENAI_API_KEY", "test"))
        self.enterContext(patch.object(settings, "OPENAI_PAID_AUDIO", True))
        self.reserve = self.enterContext(patch.object(db, "fetchval", return_value=TODAY))
        self.execute = self.enterContext(patch.object(db, "execute", return_value="UPDATE 1"))
        self.fetch = self.enterContext(patch.object(db, "fetch", return_value=[]))
        self.post = self.enterContext(patch("httpx.AsyncClient.post", return_value=response()))

    def test_classifier_preserves_priority_and_plans(self):
        for text, kind in [
            ("Привіт", "simple"), ("шо такое кеш", "simple"), ("що таке кеш?", "simple"), ("Яка погода?", "tool_use"),
            ("Порівняй прогноз", "complex"), ("x" * 200, "complex"),
        ]:
            self.assertEqual(classify_complexity(text), kind)
            expected = "gpt-5.4" if kind == "complex" else "gpt-5.4-mini"
            self.assertEqual(get_model(kind, "free"), expected)
            self.assertEqual(get_model(kind, "byok", "personal"), "gpt-5.4")
        self.post.assert_not_called()

    async def test_short_question_uses_current_persona_in_one_call(self):
        with (
            patch.object(NeuronService, "apply_daily_bonus_if_needed"),
            patch.object(NeuronService, "can_afford", return_value=True),
            patch.object(NeuronService, "spend", return_value=1),
            patch.object(AIService, "save_message"),
        ):
            for slot, name in [("itasist", "Кент"), ("official", "Асистент"), ("surzhyk", "Бро")]:
                self.post.reset_mock()
                user = {"id": "test", "character_slot": slot, "character_name": "Legacy"}
                self.assertEqual(await AIService.ask(user, "шо такое кеш"), ("Test", 1))
                self.post.assert_awaited_once()
                payload = self.post.await_args.kwargs["json"]
                self.assertEqual(payload["model"], "gpt-5.4-mini")
                self.assertIn(name, payload["messages"][0]["content"])
                self.assertNotIn("Legacy", payload["messages"][0]["content"])

    def test_friend_follows_the_new_question_after_a_language_change(self):
        from app.core.characters import reply_style
        self.assertIn("по-русски", reply_style("itasist", "почему телефон тормозит, шо делать?"))
        self.assertIn("українською", reply_style("itasist", "шо таке кеш"))
        self.assertNotIn("по-русски", reply_style("official", "что такое кеш"))

    async def test_role_change_keeps_context_and_refreshes_style(self):
        self.fetch.return_value = [{"role": "assistant", "content": "Та глянь, шо там"}]
        user = {"id": "test", "character_slot": "official"}
        await AIService._ask_model(user, "что делать?", "gpt-5.4-mini", "test", None)
        messages = self.post.await_args.kwargs["json"]["messages"]
        self.assertEqual(messages[-3]["content"], "Та глянь, шо там")
        self.assertEqual(messages[-2]["role"], "system")
        self.assertIn("літературною українською", messages[-2]["content"])
        self.assertEqual(messages[-1]["content"], "что делать?")

    async def test_reused_transport_keeps_credentials_per_request(self):
        llm.start_client()
        self.addAsyncCleanup(llm.close_client)
        for key in ("test", "personal"):
            await llm.post("https://api.openai.com/v1/chat/completions", key, 5)
        self.assertEqual([c.kwargs["headers"]["Authorization"] for c in self.post.await_args_list],
                         ["Bearer test", "Bearer personal"])

    async def test_first_profile_and_repeated_profile_have_correct_balance(self):
        from datetime import datetime, timedelta, timezone
        from app.api.v1.users import get_me
        profile = {"id": "test", "character_slot": "kent", "neuron_balance": 0}
        with patch.object(NeuronService, "apply_daily_bonus_if_needed", return_value=100) as bonus:
            initial = await get_me(profile)
            self.assertEqual(initial.neuron_balance, 100)
            self.assertEqual(initial.character_slot, "itasist")
            profile.update(neuron_reset_at=datetime.now(timezone.utc) + timedelta(hours=1), neuron_balance=94)
            self.assertEqual((await get_me(profile)).neuron_balance, 94)
            bonus.assert_awaited_once()

    async def test_spend_skips_unbilled_users(self):
        self.execute.return_value = "UPDATE 0"
        self.assertEqual(await NeuronService.spend("test", "simple"), 0)
        self.assertIn("plan <> 'byok'", self.execute.await_args.args[0])

    def test_public_supabase_ca_requires_hostname_verification(self):
        for host in ("db.example.supabase.co", "example.pooler.supabase.com"):
            context = db._supabase_tls(f"postgresql://{host}/postgres")
            self.assertTrue(context.check_hostname)
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertIsNone(db._supabase_tls("postgresql://localhost/test"))

    async def test_fallback_tool_iterations_and_reflection(self):
        self.reserve.side_effect = [None, TODAY, TODAY, TODAY]
        calls = [{"id": "a", "type": "function", "function": {"name": "test", "arguments": "{}"}}]
        self.post.side_effect = [
            response(None, 100, calls), response("draft", 54), response("checked", 70),
        ]
        with (
            patch("app.services.ai_service.execute_tool", AsyncMock(return_value="result")),
            patch.object(NeuronService, "apply_daily_bonus_if_needed"),
            patch.object(NeuronService, "can_afford", return_value=True),
            patch.object(NeuronService, "spend", return_value=25),
            patch.object(AIService, "save_message") as save,
        ):
            result = await AIService.ask({"id": "test", "plan": "free", "character_slot": "surzhyk"}, "Порівняй числа")
        self.assertEqual(result, ("checked", 25))
        reflection = self.post.await_args.kwargs["json"]["messages"]
        self.assertIn("Бро", reflection[0]["content"])
        self.assertEqual(reflection[1]["content"], "Порівняй числа")
        self.assertEqual(save.await_args.args[4], "gpt-5.4-mini")
        self.assertEqual([c.args[1] for c in self.reserve.await_args_list],
                         ["senior", "junior", "junior", "junior"])
        self.assertEqual([c.args[-1] for c in self.execute.await_args_list], [100, 54, 70])
        for call in self.post.await_args_list:
            payload = call.kwargs["json"]
            self.assertEqual(payload["model"], "gpt-5.4-mini")
            self.assertEqual(payload["max_completion_tokens"], 1500)
            self.assertNotIn("max_tokens", payload)
            self.assertEqual(payload["reasoning_effort"], "none")
        self.assertEqual(self.post.await_args_list[0].kwargs["json"]["tool_choice"], "auto")
        self.assertNotIn("tools", self.post.await_args.kwargs["json"])

    async def test_memory_and_legacy_client_share_budget(self):
        self.post.return_value = response('{"hobbies":"chess"}')
        facts = await extract_and_save("user", "I like chess", {}, "plus", "test")
        self.assertEqual(facts, {"hobbies": "chess"})
        self.assertEqual(self.post.await_args.kwargs["json"]["max_completion_tokens"], 200)
        self.assertEqual(self.execute.await_args_list[0].args[-1], 52)
        self.assertEqual(self.execute.await_args.args[1], facts)
        await llm.LLMService.chat("Hello", "Test")
        self.assertEqual(self.reserve.await_count, 2)
        self.assertEqual(self.reserve.await_args.args[1], "junior")

    async def test_exhaustion_or_missing_table_prevents_network(self):
        self.reserve.return_value = None
        with self.assertRaises(quota.QuotaExceeded):
            await llm.complete(MESSAGES, "gpt-5.4", "test", config.CHAT)
        self.assertEqual(self.reserve.await_count, 2)
        self.assertEqual(await AIService._reflect("draft", "gpt-5.4", "test"), ("draft", "gpt-5.4"))
        self.assertEqual(await extract_and_save("user", "I like chess", {}, "plus", "test"), {})
        self.reserve.side_effect = RuntimeError("db secret")
        with self.assertRaises(quota.ProviderError) as ctx:
            await llm.LLMService.chat("Hello", "Test")
        self.assertNotIn("secret", str(ctx.exception))
        self.post.assert_not_called()

    async def test_byok_does_not_use_system_quota(self):
        _, model = await llm.complete(MESSAGES, "gpt-5.4", "personal", config.CHAT)
        self.assertEqual(model, "gpt-5.4")
        self.reserve.assert_not_called()
        self.execute.assert_not_called()

    async def test_unrecognized_model_is_never_sent(self):
        with self.assertRaises(quota.ProviderError):
            await llm.complete(MESSAGES, "unlisted", "test", config.CHAT)
        self.post.assert_not_called()

    async def test_malformed_tool_reply_still_counts_usage(self):
        self.post.return_value = response(None, 75, [{"id": "test"}])
        with self.assertRaises(quota.ProviderError):
            await AIService._call_openai(MESSAGES.copy(), "gpt-5.4-mini", "test", {})
        self.assertEqual(self.execute.await_args.args[-1], 75)

    async def test_api_quota_error_preserves_status_and_neurons(self):
        from app.api.v1.chat import ChatRequest, send_message
        from fastapi import HTTPException
        self.reserve.return_value = None
        with (
            patch.object(NeuronService, "apply_daily_bonus_if_needed"),
            patch.object(NeuronService, "can_afford", return_value=True),
            patch.object(NeuronService, "spend") as spend,
            self.assertRaises(HTTPException) as ctx,
        ):
            await send_message(ChatRequest(message="Привіт"), {"id": "test"})
        self.assertEqual(ctx.exception.status_code, 429)
        self.assertIn("00:00 UTC", ctx.exception.detail)
        spend.assert_not_called()
        self.post.assert_not_called()

    async def test_ambiguous_failures_retain_reservation(self):
        self.post.side_effect = [
            httpx.ReadTimeout("secret"), httpx.Response(503, text="secret"),
            httpx.Response(200, text="secret"), response(total=None),
        ]
        for _ in range(3):
            with self.assertRaises(quota.ProviderError) as ctx:
                await llm.complete(MESSAGES, "gpt-5.4", "test", config.CHAT)
            self.assertNotIn("secret", str(ctx.exception))
        await llm.complete(MESSAGES, "gpt-5.4", "test", config.CHAT)
        self.execute.assert_not_called()
        self.assertEqual(self.post.await_count, 4)

    async def test_rejection_has_no_retry_or_error_body_in_logs(self):
        for status in (401, 429):
            self.post.return_value = httpx.Response(status, text="private test detail")
            with self.assertLogs(llm.logger) as logs, self.assertRaises(quota.ProviderError) as ctx:
                await llm.complete(MESSAGES, "gpt-5.4", "test", config.CHAT)
            self.assertEqual(ctx.exception.status, 429 if status == 429 else 503)
            self.assertNotIn("private", str(logs.output) + str(ctx.exception))
            self.assertEqual(self.execute.await_args.args[-1], 0)
        self.assertEqual(self.post.await_count, 2)

    async def test_voice_replies_can_be_enabled_separately_from_whisper(self):
        self.post.return_value = httpx.Response(200, json={"text": "hello"})
        with patch.object(settings, "OPENAI_TTS_ENABLED", False):
            self.assertEqual(await WhisperService.transcribe(b"sample", "test"), "hello")
            for user in ({"plan": "pro"}, {"plan": "byok", "byok_key": "personal"}):
                self.assertIsNone(await AIService.synthesize_voice("hello", user))
        self.post.assert_awaited_once()

        self.post.return_value = httpx.Response(200, content=b"voice reply")
        with patch.object(settings, "OPENAI_TTS_ENABLED", True):
            self.assertEqual(await AIService.synthesize_voice("hello", {"plan": "pro"}), b"voice reply")
        self.assertEqual(self.post.await_count, 2)
        self.assertEqual(self.post.await_args.kwargs["json"]["model"], "tts-1")

    async def test_audio_is_separate_but_stops_when_exhausted(self):
        self.post.return_value = httpx.Response(200, json={"text": "hello"})
        self.assertEqual(await WhisperService.transcribe(b"sample", "test"), "hello")
        self.assertEqual(self.post.await_args.kwargs["data"]["model"], "whisper-1")
        self.fetch.return_value = [{"tier": t, "spent": config.token_limit(t)} for t in ("senior", "junior")]
        with self.assertRaises(quota.QuotaExceeded):
            await WhisperService.transcribe(b"sample", "test")
        with patch.object(settings, "OPENAI_TTS_ENABLED", True):
            self.assertIsNone(await AIService.synthesize_voice("hello", {"plan": "pro"}))
        self.post.assert_awaited_once()
        self.reserve.assert_not_called()
