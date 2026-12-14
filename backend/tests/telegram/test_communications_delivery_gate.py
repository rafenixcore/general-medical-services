"""No direct Telegram API call may bypass the communications switch."""

import pytest

from backend.app.api.routes.telegram_notification_webhook import (
    _answer_callback,
    _edit_telegram_message,
    _send_telegram_message,
)
from backend.app.application.notifications.providers import TelegramNotificationProvider
from backend.app.application.telegram.bot_client import TelegramBotClient
from backend.app.core.config import settings


def test_all_direct_telegram_senders_stop_when_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    monkeypatch.setattr(settings, "telegram_bot_token", "assistant-token")
    monkeypatch.setattr(settings, "telegram_notification_bot_token", "alerts-token")
    calls = []
    monkeypatch.setattr("httpx.post", lambda *args, **kwargs: calls.append((args, kwargs)))

    assistant = TelegramBotClient()
    assert assistant.send_message("123", "Hola") is False
    assert assistant.send_document("123", b"pdf", "turno.pdf") is False
    with pytest.raises(RuntimeError, match="disabled"):
        TelegramNotificationProvider().send("123", "Aviso")
    assert _send_telegram_message("123", "Hola")["status"] == "bot_disabled"
    assert _edit_telegram_message("123", 1, "Hola")["status"] == "bot_disabled"
    assert _answer_callback("callback")["status"] == "bot_disabled"
    assert calls == []
