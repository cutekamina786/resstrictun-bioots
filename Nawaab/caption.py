import re
import html as _html
from pyrogram import Client, filters, enums
from pyrogram.types import Message
from database.db import db

# ======================================================
# Caption helpers (used by start.py and settings.py)
#
#  * NO custom caption set  -> the ORIGINAL caption of the post is used as it is (no bot caption).
#  * Custom caption set     -> ORIGINAL caption first, then the extra caption below it.
#  * {original} inside the custom caption puts the original caption at that exact place.
#  * {no_original} inside the custom caption drops the original caption completely.
#  * {filename} / {size} are replaced too.
#
#  Placeholders are replaced with a plain regex (NOT str.format), so any "{" or "}" in a caption
#  can never crash an upload again ("Single '}' encountered in format string").
# ======================================================
_PLACEHOLDER = re.compile(r"\{(original|filename|size|no_original)\}", re.IGNORECASE)
_TAGS = re.compile(r"<[^>]+>")


def humansize(size) -> str:
    try:
        size = float(size or 0)
    except Exception:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    n = 0
    while size >= 1024 and n < len(units) - 1:
        size /= 1024
        n += 1
    return f"{round(size, 2)} {units[n]}"


def original_html(msg) -> str:
    """Original caption of a post, as HTML (keeps bold / links / spoilers, and escapes < > &)."""
    cap = getattr(msg, "caption", None)
    if not cap:
        return ""
    try:
        return cap.html
    except Exception:
        return _html.escape(str(cap))


def build_caption(template, original="", filename="", size=""):
    """Returns the final caption as HTML, or None when there is nothing to write."""
    original = original or ""
    if not template:
        return original or None
    state = {"has_original": False, "skip_original": False}

    def _rep(m):
        key = m.group(1).lower()
        if key == "original":
            state["has_original"] = True
            return original
        if key == "no_original":
            state["skip_original"] = True
            return ""
        if key == "filename":
            return _html.escape(filename or "")
        return size or ""

    out = _PLACEHOLDER.sub(_rep, template).strip()
    if original and not state["has_original"] and not state["skip_original"]:
        out = f"{original}\n\n{out}" if out else original
    return out or None


def fit_caption(caption, limit=1024):
    """Telegram caption limit: 1024 (4096 for Premium accounts). Returns (text, is_html).
    Too long -> plain text cut to the limit, so the upload never fails because of the length."""
    caption = caption or ""
    plain = _html.unescape(_TAGS.sub("", caption))
    if len(plain) <= limit:
        return caption, True
    return plain[:limit - 1] + "…", False


def _strip_command(text: str) -> str:
    return re.sub(r"^/\S+\s*", "", text or "", count=1).strip()


# ======================================================
# /set_caption (or /setcaption) - Set Custom Caption
# ======================================================
@Client.on_message(filters.command(["set_caption", "setcaption"]) & filters.private)
async def set_caption(client: Client, message: Message):
    user_id = message.from_user.id

    # 1. Ensure User Exists
    if not await db.is_user_exist(user_id):
        await db.add_user(user_id, message.from_user.first_name)

    # 2. Validate Input
    if len(message.command) < 2:
        return await message.reply_text(
            "<b>⚠️ Usage Error</b>\n\n"
            "Please provide the caption text after the command.\n\n"
            "<b>Correct Format:</b>\n"
            "<code>/setcaption {original}\n\nYour extra caption here</code>\n\n"
            "<b>How it works:</b>\n"
            "• Without a custom caption → the <b>original caption</b> of the post is used.\n"
            "• With a custom caption → <b>original caption + your extra caption</b>.\n\n"
            "<b>Placeholders:</b>\n"
            "• <code>{original}</code> : Original caption (put it wherever you want)\n"
            "• <code>{no_original}</code> : Remove the original caption, use only yours\n"
            "• <code>{filename}</code> : File Name\n"
            "• <code>{size}</code> : File Size\n\n"
            "<i>Example:</i> <code>/setcaption {original}\n\n🔥 Join @YourChannel</code>",
            parse_mode=enums.ParseMode.HTML
        )

    # 3. Read caption (keep bold / links / formatting the user typed)
    try:
        caption = _strip_command(message.text.html)
    except Exception:
        caption = _strip_command(message.text)
    if not caption:
        caption = _strip_command(message.text)

    # 4. Preview with a sample post, then save
    preview = build_caption(caption, "Original caption of the post", "Video_File_2024.mp4", "1.2 GB") or ""
    try:
        await message.reply_text(
            "<b>✅ Custom Caption Saved!</b>\n\n"
            "<b>Preview:</b>\n"
            f"{preview}\n\n"
            "<i>This caption will be applied to your future downloads.</i>",
            parse_mode=enums.ParseMode.HTML
        )
    except Exception:
        return await message.reply_text(
            "<b>❌ Invalid caption formatting</b>\n\n"
            "<i>Please check your formatting / HTML tags and try again.</i>",
            parse_mode=enums.ParseMode.HTML
        )
    await db.set_caption(user_id, caption)

# ======================================================
# /see_caption - View Current Caption
# ======================================================
@Client.on_message(filters.command(["see_caption", "seecaption"]) & filters.private)
async def see_caption(client: Client, message: Message):
    user_id = message.from_user.id

    # 1. Ensure User Exists
    if not await db.is_user_exist(user_id):
        await db.add_user(user_id, message.from_user.first_name)

    # 2. Fetch Caption
    caption = await db.get_caption(user_id)

    if caption:
        preview = build_caption(caption, "Original caption of the post", "Video_File_2024.mp4", "1.2 GB") or ""
        await message.reply_text(
            "<b>📝 Your Custom Caption</b>\n\n"
            f"<code>{_html.escape(caption)}</code>\n\n"
            f"<b>Preview:</b>\n{preview}\n\n"
            "<i>To delete this, use /del_caption</i>",
            parse_mode=enums.ParseMode.HTML
        )
    else:
        await message.reply_text(
            "<b>❌ No Caption Set</b>\n\n"
            "Your uploads use the <b>original caption</b> of each post.\n"
            "<i>Use /setcaption to add an extra caption.</i>",
            parse_mode=enums.ParseMode.HTML
        )

# ======================================================
# /del_caption - Delete Custom Caption
# ======================================================
@Client.on_message(filters.command(["del_caption", "delcaption"]) & filters.private)
async def del_caption(client: Client, message: Message):
    user_id = message.from_user.id

    # 1. Ensure User Exists
    if not await db.is_user_exist(user_id):
        await db.add_user(user_id, message.from_user.first_name)

    # 2. Check if caption exists
    caption = await db.get_caption(user_id)

    if not caption:
        return await message.reply_text(
            "<b>⚠️ No Caption Found</b>\n\n"
            "You don't have a custom caption set.",
            parse_mode=enums.ParseMode.HTML
        )

    # 3. Delete from Database
    await db.del_caption(user_id)

    await message.reply_text(
        "<b>🗑 Custom Caption Removed</b>\n\n"
        "<i>Your uploads will now use the original caption of each post.</i>",
        parse_mode=enums.ParseMode.HTML
    )
