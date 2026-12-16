"""
Premium (custom) emoji + coloured / icon buttons for Pyrogram / Pyrofork bots.

This is the Pyrogram twin of the python-telegram-bot layer used by the Premium Store bot:
the same emoji_config.py, the same placeholder -> custom emoji id idea.

WHAT IT DOES
------------
* Settings live in emoji_config.py  (normal emoji  ->  custom emoji id).
* Every bot message / caption that is sent with HTML parsing and contains a configured
  placeholder emoji is sent with the Premium emoji:  <emoji id="...">🔥</emoji>
* Inline buttons:
    - a LEADING emoji of the button text becomes the button's Premium icon,
    - every button gets a colour: green (success) / red (danger) / blue (primary).
      Use  btn(...) / url_btn(...)  to choose a colour yourself; every other button
      gets a colour picked from its label (Back / Close / Cancel = red, Buy / Join /
      Next = green, everything else = blue).
* If Telegram refuses a Premium version of a message, it is re-sent with normal emoji.
* Existing handlers are untouched: install() wraps the Client send / edit methods once.

ENV SWITCHES
------------
    PREMIUM_EMOJI=false   -> normal emoji everywhere
    COLOR_BUTTONS=false   -> no button colours / icons

REQUIREMENT FOR BUTTON COLOURS / ICONS
--------------------------------------
Needs a Pyrofork build that has the Bot API 9.4 button style (raw KeyboardButtonStyle).
On an older build everything else keeps working; buttons simply have no colour / icon.
"""

import contextvars
import copy
import functools
import inspect
import logging
import os
import re
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:                                    # inside a package (TG-to-YT bot)
    from . import emoji_config
except ImportError:                     # top level module (Save Restriction bot)
    import emoji_config

logger = logging.getLogger(__name__)

VS16 = "\ufe0f"        # emoji presentation selector
ZWJ = "\u200d"         # zero width joiner
KEYCAP = "\u20e3"      # 1️⃣ = 1 + VS16 + KEYCAP

MAX_ENTITIES = 90      # Telegram allows 100 entities per message; keep a safety margin
_MAX_FAILURES = 5      # this many Telegram refusals in a row -> Premium emoji switched off
_ERROR_HINTS = ("emoji", "entit", "icon", "document invalid", "custom", "button", "style",
                "premium", "parse")


# ─────────────────────────────────────────────────────────────────────────────
# UTF-16 helper
# ─────────────────────────────────────────────────────────────────────────────

def utf16_length(text: str) -> int:
    """Telegram counts offsets / lengths in UTF-16 code units (an astral emoji = 2 units)."""
    return len(text.encode("utf-16-le")) // 2


# ─────────────────────────────────────────────────────────────────────────────
# Config -> compiled matcher
# ─────────────────────────────────────────────────────────────────────────────

def _valid_id(value: Any) -> str:
    text = str(value).strip() if value is not None else ""
    return text if text.isdigit() else ""


def _strip_vs(text: str) -> str:
    return text.replace(VS16, "")


def _placeholder_regex(placeholder: str) -> str:
    """Regex for one placeholder; the variation selector (FE0F) is optional everywhere."""
    parts = []
    for ch in placeholder:
        if ch == VS16:
            continue
        parts.append(re.escape(ch))
        if ch not in (ZWJ, KEYCAP):
            parts.append(VS16 + "?")
    return "".join(parts)


def compile_emojis(emojis: Sequence[Dict[str, Any]]):
    """
    emojis = [{"placeholder": "🔥", "emoji_id": "123"}, ...]
    Returns (compiled_regex_or_None, {placeholder_without_FE0F: emoji_id}).
    Entries without a numeric emoji_id are ignored. Longest placeholders are tried first,
    and a match never starts / ends inside a ZWJ sequence.
    """
    ids: Dict[str, str] = {}
    for item in emojis:
        placeholder = item.get("placeholder") or ""
        emoji_id = _valid_id(item.get("emoji_id"))
        if placeholder and emoji_id:
            ids[_strip_vs(placeholder)] = emoji_id      # duplicate placeholder: last one wins
    if not ids:
        return None, {}
    ordered = sorted(ids, key=len, reverse=True)
    body = "|".join(_placeholder_regex(p) for p in ordered)
    pattern = re.compile(f"(?<!{ZWJ})(?:{body})(?![{VS16}{ZWJ}])")
    return pattern, ids


_cache: Dict[str, Any] = {}


def configured_emojis() -> List[Dict[str, str]]:
    return [dict(v) for v in emoji_config.PREMIUM_EMOJIS.values()]


def _matcher(emojis: Optional[Sequence[Dict[str, Any]]] = None):
    if emojis is not None:
        return compile_emojis(emojis)
    if "m" not in _cache:
        _cache["m"] = compile_emojis(configured_emojis())
    return _cache["m"]


def reload_config() -> None:
    _cache.clear()


def has_premium_ids() -> bool:
    return _matcher()[0] is not None


# ─────────────────────────────────────────────────────────────────────────────
# HTML texts  ->  <emoji id="..">🔥</emoji>
# ─────────────────────────────────────────────────────────────────────────────

_TAG_SPLIT = re.compile(r"(<[^>]*>)")
_TAG_NAME = re.compile(r"^<\s*(/?)\s*([A-Za-z][\w-]*)")
_NO_EMOJI_INSIDE = {"code", "pre", "a", "emoji", "tg-emoji"}   # no emoji entities in these


def html_with_premium(text: str, emojis: Optional[Sequence[Dict[str, Any]]] = None) -> str:
    """Replace configured placeholder emoji of an HTML text by <emoji id=".."> tags."""
    pattern, ids = _matcher(emojis)
    if not pattern or not text:
        return text
    out: List[str] = []
    skip = 0
    count = 0
    for part in _TAG_SPLIT.split(text):
        if part.startswith("<") and part.endswith(">"):
            m = _TAG_NAME.match(part)
            if m and m.group(2).lower() in _NO_EMOJI_INSIDE:
                if part.rstrip().endswith("/>"):
                    pass
                elif m.group(1):
                    skip = max(0, skip - 1)
                else:
                    skip += 1
            out.append(part)
            continue
        if skip or count >= MAX_ENTITIES or not part:
            out.append(part)
            continue

        def repl(match):
            nonlocal count
            if count >= MAX_ENTITIES:
                return match.group(0)
            count += 1
            return f'<emoji id="{ids[_strip_vs(match.group(0))]}">{match.group(0)}</emoji>'

        out.append(pattern.sub(repl, part))
    return "".join(out)


# ─────────────────────────────────────────────────────────────────────────────
# Plain texts -> custom emoji entities (only for send_premium_message)
# ─────────────────────────────────────────────────────────────────────────────

def find_spans(text: str, emojis: Optional[Sequence[Dict[str, Any]]] = None):
    """(utf16_offset, utf16_length, python_index, emoji_id) of every placeholder in `text`."""
    pattern, ids = _matcher(emojis)
    if not pattern or not text:
        return []
    spans = []
    offset = 0
    last = 0
    for match in pattern.finditer(text):
        offset += utf16_length(text[last:match.start()])
        length = utf16_length(match.group(0))
        spans.append((offset, length, match.start(), ids[_strip_vs(match.group(0))]))
        offset += length
        last = match.end()
        if len(spans) >= MAX_ENTITIES:
            break
    return spans


def build_custom_emoji_entities(text: str, emojis: Optional[Sequence[Dict[str, Any]]] = None) -> list:
    """Pyrogram MessageEntity list (type CUSTOM_EMOJI) for a plain text message."""
    from pyrogram import enums, types
    return [
        types.MessageEntity(type=enums.MessageEntityType.CUSTOM_EMOJI, offset=off, length=ln,
                            custom_emoji_id=int(eid))
        for off, ln, _idx, eid in find_spans(text, emojis)
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Buttons: leading emoji -> icon, colour from the label
# ─────────────────────────────────────────────────────────────────────────────

def split_button_emoji(label: str, emojis: Optional[Sequence[Dict[str, Any]]] = None):
    """'🔥 Buy now' -> ('Buy now', '<emoji id>').  No Premium id / no leading emoji -> (label, None)."""
    pattern, ids = _matcher(emojis)
    if not pattern or not label:
        return label, None
    match = pattern.match(label)
    if not match:
        return label, None
    rest = label[match.end():].lstrip()
    if not rest:                       # a button that is only an emoji keeps its text
        return label, None
    return rest, ids[_strip_vs(match.group(0))]


_STYLE_FLAGS = {"primary": "bg_primary", "danger": "bg_danger", "success": "bg_success"}
_STYLE_ALIASES = {"blue": "primary", "red": "danger", "green": "success"}

_DANGER_WORDS = ("back", "close", "cancel", "logout", "log out", "delete", "remove", "stop",
                 "reject", "decline", "exit", "clear", "return", "no")
_SUCCESS_WORDS = ("buy", "upgrade", "pay", "paid", "join", "yes", "confirm", "next", "approve",
                  "activate", "premium", "try again", "retry", "login", "connect", "start", "done",
                  "save", "apply", "select all", "open")


def _plain_label(label: str) -> str:
    return re.sub(r"[^\w\s]", " ", label or "", flags=re.UNICODE).lower()


def auto_style(label: str, callback_data: Any = None) -> str:
    """Colour picked from the button label (used when no colour was chosen explicitly)."""
    words = " " + " ".join(_plain_label(label).split()) + " "
    data = callback_data.decode("utf-8", "ignore") if isinstance(callback_data, (bytes, bytearray)) \
        else str(callback_data or "")
    data = data.lower()
    if any(f" {w} " in words for w in _DANGER_WORDS) or data.startswith(("close", "cancel")):
        return "danger"
    if any(f" {w} " in words for w in _SUCCESS_WORDS) or data.startswith(("buy", "fs_retry")):
        return "success"
    return "primary"


def _norm_style(style: Optional[str]) -> Optional[str]:
    if not style:
        return None
    style = _STYLE_ALIASES.get(str(style).lower(), str(style).lower())
    return style if style in _STYLE_FLAGS else None


def btn(text: str, callback_data: Any = None, url: str = None, style: str = None, **kwargs):
    """
    Inline button with a colour.   style = "success" (green) / "danger" (red) / "primary" (blue)
    (also accepted: "green" / "red" / "blue").  No style = colour picked from the label.
    """
    from pyrogram.types import InlineKeyboardButton
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    button = InlineKeyboardButton(text, **kwargs)
    set_style(button, style)
    return button


def url_btn(text: str, url: str, style: str = None, **kwargs):
    """Inline URL button (opens a link). Same colours as btn()."""
    return btn(text, url=url, style=style, **kwargs)


def set_style(button, style: Optional[str]):
    """Remember the colour on an existing button (the colour is added when the button is sent)."""
    try:
        button._premium_style = _norm_style(style)
    except Exception:  # pragma: no cover
        pass
    return button


def _raw_has_slot(raw, name: str) -> bool:
    for klass in type(raw).__mro__:
        if name in getattr(klass, "__slots__", ()):
            return True
    return hasattr(raw, name)


def _style_class():
    try:
        from pyrogram.raw import types as raw_types
        return getattr(raw_types, "KeyboardButtonStyle", None)
    except Exception:  # pragma: no cover
        return None


def buttons_enabled() -> bool:
    return os.environ.get("COLOR_BUTTONS", "true").strip().lower() not in ("0", "false", "no", "off")


_warned_style = False


def _decorate_button(button, raw):
    """Adds colour + Premium icon to the RAW button that is about to be sent."""
    global _warned_style
    if raw is None or not buttons_enabled():
        return raw
    klass = _style_class()
    if klass is None or not _raw_has_slot(raw, "style"):
        if not _warned_style:
            _warned_style = True
            logger.info("Coloured buttons / button icons are not supported by the installed Pyrogram "
                        "build (needs Bot API 9.4 styles). Buttons are sent without colours.")
        return raw
    style = _norm_style(getattr(button, "_premium_style", None))
    if style is None:
        style = auto_style(getattr(raw, "text", "") or "", getattr(raw, "data", None))
    old_text = getattr(raw, "text", None)
    icon_id = None
    if is_active() and isinstance(old_text, str):
        new_text, icon_id = split_button_emoji(old_text)
        if icon_id:
            raw.text = new_text
    for attempt in ((style, icon_id), (style, None)):
        kwargs = {_STYLE_FLAGS[attempt[0]]: True}
        if attempt[1]:
            kwargs["icon"] = int(attempt[1])
        try:
            raw.style = klass(**kwargs)
            return raw
        except Exception as exc:
            logger.debug("Button style skipped (%s)", exc)
            if icon_id and attempt[1]:
                raw.text = old_text          # icon not possible -> keep the emoji inside the text
                icon_id = None
    return raw


def _patch_buttons() -> bool:
    from pyrogram.types import InlineKeyboardButton
    original = InlineKeyboardButton.write
    if getattr(original, "_premium_wrapped", False):
        return True

    if inspect.iscoroutinefunction(original):
        @functools.wraps(original)
        async def write(self, *args, **kwargs):
            return _decorate_button(self, await original(self, *args, **kwargs))
    else:
        @functools.wraps(original)
        def write(self, *args, **kwargs):
            return _decorate_button(self, original(self, *args, **kwargs))

    write._premium_wrapped = True  # type: ignore[attr-defined]
    InlineKeyboardButton.write = write
    return True


# ─────────────────────────────────────────────────────────────────────────────
# On / off switch, suspend switch and automatic fallback
# ─────────────────────────────────────────────────────────────────────────────

class _State:
    failures = 0
    disabled = False


_suspended: "contextvars.ContextVar[bool]" = contextvars.ContextVar("premium_emoji_suspended", default=False)


def suspend():
    """Turn the emoji conversion off for the current task (returns a token for resume())."""
    return _suspended.set(True)


def resume(token) -> None:
    try:
        _suspended.reset(token)
    except Exception:  # pragma: no cover
        _suspended.set(False)


@contextmanager
def plain():
    """with premium_emoji.plain():  ... messages sent inside keep their texts untouched
    (used for the user's saved content, which must never be changed)."""
    token = suspend()
    try:
        yield
    finally:
        resume(token)


def env_enabled() -> bool:
    return os.environ.get("PREMIUM_EMOJI", "true").strip().lower() not in ("0", "false", "no", "off")


def is_active() -> bool:
    return env_enabled() and not _State.disabled and has_premium_ids()


def reset_state() -> None:
    _State.failures = 0
    _State.disabled = False


def _note_success() -> None:
    _State.failures = 0


def _note_failure(exc: Exception) -> None:
    _State.failures += 1
    logger.warning("Premium emoji refused by Telegram (%s) - sent with normal emoji instead.", exc)
    if _State.failures >= _MAX_FAILURES:
        _State.disabled = True
        logger.error(
            "Premium emoji switched OFF after %d refusals in a row. The owner account of this bot "
            "needs Telegram Premium and every emoji_id must be a valid custom emoji id. "
            "Restart the bot after fixing it.", _MAX_FAILURES)


def _looks_like_emoji_error(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    if "floodwait" in name or "flood" in name:
        return False
    message = (str(exc) + " " + name).lower().replace("_", " ")
    if "not modified" in message:
        return False
    return any(hint in message for hint in _ERROR_HINTS)


def is_supported() -> bool:
    """True when the installed Pyrogram can send custom emoji (Pyrogram 2.x / Pyrofork)."""
    try:
        from pyrogram.raw import types as raw_types
        return hasattr(raw_types, "MessageEntityCustomEmoji")
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Wrapping the Client's send / edit methods (done once, from install())
# ─────────────────────────────────────────────────────────────────────────────

# method name -> text argument
_METHODS = {
    "send_message": "text",
    "edit_message_text": "text",
    "send_photo": "caption",
    "send_video": "caption",
    "send_animation": "caption",
    "send_document": "caption",
    "send_audio": "caption",
    "send_voice": "caption",
    "edit_message_caption": "caption",
}


def _mode_name(mode, client) -> Optional[str]:
    if mode is None:
        mode = getattr(client, "parse_mode", None)
    if mode is None:
        return None
    name = getattr(mode, "name", None) or str(mode)
    return str(name).upper().split(".")[-1]


def _html_capable(mode, client) -> bool:
    return _mode_name(mode, client) in ("HTML", "DEFAULT")


def _premiumize(self, bound, text_arg: str) -> bool:
    """Rewrite the text / caption (and a media caption) inside `bound`. True if anything changed."""
    args = bound.arguments
    changed = False

    text = args.get(text_arg)
    if isinstance(text, str) and text and _html_capable(args.get("parse_mode"), self):
        new_text = html_with_premium(text)
        if new_text != text:
            args[text_arg] = new_text
            changed = True

    media = args.get("media")                       # edit_message_media(InputMedia...)
    if media is not None and not isinstance(media, (list, tuple)):
        caption = getattr(media, "caption", None)
        if isinstance(caption, str) and caption and _html_capable(getattr(media, "parse_mode", None), self):
            new_caption = html_with_premium(caption)
            if new_caption != caption:
                new_media = copy.copy(media)
                new_media.caption = new_caption
                args["media"] = new_media
                changed = True
    return changed


def _make_wrapper(original, text_arg: str):
    sig = inspect.signature(original)

    @functools.wraps(original)
    async def wrapper(self, *args, **kwargs):
        if (not is_active() or _suspended.get() or not getattr(self, "bot_token", None)):
            return await original(self, *args, **kwargs)     # user sessions / disabled: untouched
        try:
            bound = sig.bind(self, *args, **kwargs)
            changed = _premiumize(self, bound, text_arg)
        except Exception as exc:  # never let the emoji layer break a message
            logger.debug("Premium emoji skipped (%s)", exc)
            changed = False
        if not changed:
            return await original(self, *args, **kwargs)
        try:
            result = await original(*bound.args, **bound.kwargs)
        except Exception as exc:
            if not _looks_like_emoji_error(exc):
                raise
            _note_failure(exc)
            return await original(self, *args, **kwargs)      # same message, normal emoji
        _note_success()
        return result

    wrapper._premium_wrapped = True  # type: ignore[attr-defined]
    return wrapper


def install() -> None:
    """Wrap the Client's send / edit methods + buttons (idempotent). Call once at start-up."""
    if not is_supported():
        logger.warning("Premium emoji: the installed Pyrogram has no custom emoji support "
                       "(install pyrofork). Normal emoji everywhere.")
        return
    from pyrogram import Client
    patched = []
    for name, text_arg in _METHODS.items():
        original = getattr(Client, name, None)
        if original is None or getattr(original, "_premium_wrapped", False):
            continue
        setattr(Client, name, _make_wrapper(original, text_arg))
        patched.append(name)
    original = getattr(Client, "edit_message_media", None)
    if original is not None and not getattr(original, "_premium_wrapped", False):
        setattr(Client, "edit_message_media", _make_wrapper(original, "__none__"))
        patched.append("edit_message_media")
    try:
        _patch_buttons()
    except Exception as exc:  # pragma: no cover
        logger.warning("Button colours could not be enabled (%s).", exc)

    ids = len(compile_emojis(configured_emojis())[1])
    if not env_enabled():
        logger.info("Premium emoji: OFF (PREMIUM_EMOJI=false) - normal emoji everywhere.")
    elif not ids:
        logger.info("Premium emoji: no emoji_id set in emoji_config.py yet - normal emoji everywhere.")
    else:
        logger.info("Premium emoji: ON (%d emoji ids configured, %d client methods wrapped).",
                    ids, len(patched))


# ─────────────────────────────────────────────────────────────────────────────
# Optional: send one plain-text message with explicit emoji entities
# ─────────────────────────────────────────────────────────────────────────────

async def send_premium_message(client, chat_id, text: str, **kwargs):
    """send_message() of a PLAIN text (parse_mode disabled) with custom emoji entities."""
    from pyrogram import enums
    entities = build_custom_emoji_entities(text) if (env_enabled() and is_supported()) else []
    if entities:
        try:
            return await client.send_message(chat_id, text, entities=entities,
                                             parse_mode=enums.ParseMode.DISABLED, **kwargs)
        except Exception as exc:
            if not _looks_like_emoji_error(exc):
                raise
            _note_failure(exc)
    return await client.send_message(chat_id, text, parse_mode=enums.ParseMode.DISABLED, **kwargs)
