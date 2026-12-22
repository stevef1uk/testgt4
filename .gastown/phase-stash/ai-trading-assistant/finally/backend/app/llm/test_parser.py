"""Unit tests for the resilient reply parser."""
from app.llm.parser import clean_reply, parse_llm_reply


def test_reply_key_returns_text_without_braces():
    parsed = parse_llm_reply('{"reply": "Hi there"}')
    assert parsed.reply == "Hi there"
    assert parsed.trade is None
    assert parsed.watchlist_actions == []


def test_alternate_text_keys_are_accepted():
    for key in ("response", "message", "content"):
        assert parse_llm_reply('{"%s": "Yo"}' % key).reply == "Yo"


def test_trade_object_becomes_trade_and_confirmation():
    trade = {"action": "buy", "ticker": "AAPL", "quantity": 2}
    parsed = parse_llm_reply('{"action": "buy", "ticker": "AAPL", "quantity": 2}')
    assert parsed.trade == trade
    assert parsed.reply == "Order BUY 2 AAPL: executed."
    assert "{" not in parsed.reply


def test_fenced_json_is_unwrapped():
    parsed = parse_llm_reply('```json\n{"reply": "Fenced"}\n```')
    assert parsed.reply == "Fenced"


def test_malformed_json_returns_text_with_fences_removed():
    parsed = parse_llm_reply('```json\n{"reply": "oops"\n```')
    assert parsed.trade is None
    assert parsed.watchlist_actions == []
    assert parsed.reply == '{"reply": "oops"'


def test_plain_text_passes_through():
    parsed = parse_llm_reply("Just text")
    assert parsed.reply == "Just text"
    assert parsed.trade is None


def test_watchlist_actions_are_extracted():
    parsed = parse_llm_reply(
        '{"reply": "Added", "watchlist_actions": [{"action": "add", "ticker": "PYPL"}]}'
    )
    assert parsed.reply == "Added"
    assert parsed.watchlist_actions == [{"action": "add", "ticker": "PYPL"}]


def test_empty_input_is_empty_reply():
    assert parse_llm_reply(None).reply == ""
    assert parse_llm_reply("").reply == ""


def test_clean_reply_strips_control_characters():
    assert clean_reply("a\x00b\r\n\r\n\r\n\r\nc") == "ab\n\nc"