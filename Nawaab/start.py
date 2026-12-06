# Developed by: Vip Nawaab
# Telegram: Team Nawaab
import os
import re
import asyncio
import random
import time
import shutil
import pyrogram
import requests
import html as _html
from pyrogram import Client, filters, enums
from pyrogram.errors import (
    FloodWait, UserIsBlocked, InputUserDeactivated, UserAlreadyParticipant,
    InviteHashExpired, UsernameNotOccupied, AuthKeyUnregistered, UserDeactivated, UserDeactivatedBan
)
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message, CallbackQuery, InputMediaPhoto, ReplyKeyboardRemove
from config import API_ID, API_HASH, ERROR_MESSAGE, OWNER_USERNAME, OWNER_LINK, CHANNEL_NAME, CHANNEL_LINK
from database.db import db
from Nawaab.targetchat import (
    explain_error, dest_error_kind, preflight, user_preflight, pending_forward, fmt_wait,
    fwd_buttons, FWD_ASK, mode_label
)
from Nawaab.caption import original_html, build_caption, fit_caption, humansize
import math
from logger import LOGGER
logger = LOGGER(__name__)
SUBSCRIPTION = os.environ.get('SUBSCRIPTION', 'https://graph.org/file/242b7f1b52743938d81f1.jpg')
FREE_LIMIT_SIZE = 2 * 1024 * 1024 * 1024
FREE_LIMIT_DAILY = 3
# Flood-wait protection: after every BATCH_PAUSE_EVERY downloaded+uploaded files, pause BATCH_PAUSE_SECONDS
# seconds (works in both As Bot and As User mode, every batch size: 500 / 800 / more files).
BATCH_PAUSE_EVERY = 3
BATCH_PAUSE_SECONDS = 3
REACTIONS = [
    "👍", "❤️", "🔥", "🥰", "👏", "😁", "🤔", "🤯", "😱",
    "😢", "🎉", "🤩", "🙏", "👌", "🕊",
    "🥴", "😍", "🐳", "❤️‍🔥", "🌚", "💯", "🤣", "⚡",
    "🏆", "💔", "🤨", "😐", "🍓", "🍾", "💋", "😈", "😴",
    "😭", "🤓", "👻", "👨‍💻", "👀", "🎃", "🙈", "😇", "😨", "🤝",
    "✍", "🤗", "🫡", "🎅", "🎄", "☃", "💅", "🤪", "🗿", "🆒",
    "💘", "🙉", "🦄", "😘", "💊", "🙊", "😎", "👾", "🤷‍♂️", "🤷‍♀️",
    "😡"
]


dev_text = f"👨‍💻 Mind Behind This Bot:\n• {OWNER_USERNAME}"
channels_text = f"📢 Official Channels:\n• {CHANNEL_NAME}\n\nStay updated for new features!"

class script(object):
   
    START_TXT = """<b>👋 Hello {},</b>
<b>🤖 I am <a href=https://t.me/{}>{}</a></b>
<i>Your Professional Restricted Content Saver Bot.</i>
<blockquote><b>🚀 System Status: 🟢 Online</b>
<b>⚡ Performance: 30x High-Speed Processing</b>
<b>🔐 Security: End-to-End Encrypted</b>
<b>📊 Uptime: 99.99% Guaranteed</b></blockquote>
<b>👇 Select an Option Below to Get Started:</b>
"""
    HELP_TXT = """<b>📚 Comprehensive Help & User Guide</b>
<blockquote><b>1️⃣ Public Channels (No Login Required)</b></blockquote>
• Forward or send the post link directly.
• Compatible with any public channel or group.
• <i>Example Link:</i> <code>https://t.me/channel/123</code>
<blockquote><b>2️⃣ Private/Restricted Channels (Login Required)</b></blockquote>
• Use <code>/login</code> to securely connect your Telegram account.
• Send the private link (e.g., <code>t.me/c/123...</code>).
• Bot accesses content using your authenticated session.
<blockquote><b>3️⃣ Batch Downloading Mode</b></blockquote>
• <b>Premium only:</b> send <code>/batch</code>, then the starting link, then how many contents (1-100).
• Range links like <code>/10-20</code> are closed: one link = one post.
<blockquote><b>🛑 Free User Limitations:</b></blockquote>
• <b>Daily Quota:</b> 3 Files / 24 Hours
• <b>File Size Cap:</b> 2GB Maximum
<blockquote><b>💎 Premium Membership Benefits:</b></blockquote>
• Unlimited Downloads & No Restrictions.
• Priority Support & Advanced Features.
"""
    ABOUT_TXT = f"""<b>ℹ️ About This Bot</b>
<blockquote><b>╭────[ 🧩 Technical Stack ]────⍟</b>
<b>├⍟ 🤖 Bot Name : <a href=http://t.me/Nawaab_SaveRestrictionBot>Save Content Bot</a></b>
<b>├⍟ 👨‍💻 Developer : <a href={OWNER_LINK}>MS BRO</a></b>
<b>├⍟ 📚 Library : <a href='https://docs.pyrogram.org/'>Pyrogram</a></b>
<b>├⍟ 🐍 Language : <a href='https://www.python.org/'>Python</a></b>
<b>├⍟ 🗄 Database : <a href='https://www.mongodb.com/'>MongoDB</a></b>
<b>├⍟ 📡 Hosting : Dedicated High-Speed VPS & Heroku</b>
<b>╰───────────────⍟</b></blockquote>
"""
    PREMIUM_TEXT = f"""<b>💎 Premium Membership Plans</b>
<b>Unlock Unlimited Access & Advanced Features!</b>
<blockquote><b>✨ Key Benefits:</b>
<b>♾️ Unlimited Daily Downloads</b>
<b>📂 Support for 4GB+ File Sizes</b>
<b>⚡ Instant Processing (Zero Delay)</b>
<b>🖼 Customizable Thumbnails</b>
<b>📝 Personalized Captions</b>
<b>🛂 24/7 Priority Support</b></blockquote>
<blockquote><b>💳 Pricing Options:</b></blockquote>
• <b>1 Week:</b> ₹50 / $0.5
• <b>1 Month:</b> ₹150 / $1.5
• <b>3 Month:</b> ₹300 / $3
<blockquote><b>👇 Secure Payment:</b></blockquote>
<b>💸 Now Only PhonePe Gift Card Accepting.</b>
<b>📸 Send Your Paid PhonePe Gift Card Number And Pin Number to Owner Id:</b> {OWNER_USERNAME}
<i>After Payment: Send Screenshot of Gift Card to Admin for Instant Activation.</i>
"""
    PROGRESS_BAR = """\
<b>⚡ Processing Task...</b>
<blockquote>
<b>Progress: {bar} {percentage:.1f}%</b>
<b>🚀 Speed:</b> <code>{speed}/s</code>
<b>💾 Size:</b> <code>{current} of {total}</code>
<b>⏱ Elapsed:</b> <code>{elapsed}</code>
<b>⏳ ETA:</b> <code>{eta}</code>
</blockquote>
"""
    CAPTION = f"""<b><a href="{CHANNEL_LINK}"></a></b>\n\n<b>⚜️ Powered By : <a href="https://t.me/TeamNawaab">{CHANNEL_NAME} 😎</a></b>"""
    LIMIT_REACHED = """<b>🚫 Daily Limit Exceeded</b>
<b>Your 3 free saves for today have been used.</b>
<i>Quota resets automatically after 24 hours from first download.</i>
<blockquote><b>🔓 Upgrade to Premium for Unlimited Access!</b></blockquote>
Remove all restrictions and enjoy seamless downloading.
"""
    SIZE_LIMIT = """<b>⚠️ File Size Exceeded</b>
<b>Free tier limited to 2GB per file.</b>
<blockquote><b>🔓 Upgrade to Premium</b></blockquote>
Download files up to 4GB and beyond with no limits!
"""
def humanbytes(size):
    if not size:
        return "0B"
    power = 2**10
    n = 0
    Dic_powerN = {0: ' ', 1: 'K', 2: 'M', 3: 'G', 4: 'T'}
    while size > power:
        size /= power
        n += 1
    return str(round(size, 2)) + " " + Dic_powerN[n] + 'B'
def TimeFormatter(milliseconds: int) -> str:
    seconds, milliseconds = divmod(int(milliseconds), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    tmp = ((str(days) + "d, ") if days else "") + \
        ((str(hours) + "h, ") if hours else "") + \
        ((str(minutes) + "m, ") if minutes else "") + \
        ((str(seconds) + "s, ") if seconds else "")
    return tmp[:-2] if tmp else "0s"
class batch_temp(object):
    IS_BATCH = {}
# /batch input state per user: {"step": "link" | "count", ...}  (handled in Nawaab/batch.py)
BATCH_STATE = {}
# Flood protection: the BOT downloads whenever it can read the chat. The logged-in account is only the fallback
# for chats the bot cannot read (private channels / groups it is not in) - it never uploads anything.
_BOT_BAD = {}                 # chat -> time when the bot could not read/download it (do not try again for a while)
_BOT_BAD_TTL = 900
FLOOD_AUTO_WAIT_MAX = 2 * 3600    # a Telegram flood wait up to 2 hours is waited out automatically (no stop)
def _bot_can_try(chat):
    return time.time() - _BOT_BAD.get(chat, 0) > _BOT_BAD_TTL
def _bot_mark_bad(chat):
    _BOT_BAD[chat] = time.time()
# ---- /batch auto-continue: after a finished batch the next one starts by itself after AUTO_DELAY seconds ----
AUTO_DELAY = 11
AUTO_TICKS = (3, 6, 9, 11)          # live countdown: shown at 3s, 6s, 9s and 11s
AUTO_STATE = {}                     # uid -> {"task", "msg", "next_link", "count"}   (only while the countdown runs)
def stop_auto(uid):
    """Stops a running auto-continue countdown. Returns its state (or None when nothing was running)."""
    st = AUTO_STATE.pop(uid, None)
    if st:
        try:
            st["task"].cancel()
        except Exception:
            pass
    return st
async def _auto_continue(client, message, kind, target, next_id, count, base, cd_msg):
    uid = message.from_user.id
    me = asyncio.current_task()
    link = f"{base}{next_id}"
    def txt(sec):
        return (
            "<b>🔄 Auto-Continue</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"<b>Next link:</b> <code>{_html.escape(link)}</code>\n"
            f"<b>Contents:</b> <code>{count}</code>\n\n"
            f"<b>⏱ Starting in:</b> <code>{sec}s / {AUTO_DELAY}s</code>\n\n"
            "<i>Send /cancel to stop. Any other message or /batch also stops the auto start.</i>"
        )
    try:
        prev = 0
        for tick in AUTO_TICKS:
            await asyncio.sleep(tick - prev)
            prev = tick
            if AUTO_STATE.get(uid, {}).get("task") is not me:
                return
            try:
                await cd_msg.edit_text(txt(tick), parse_mode=enums.ParseMode.HTML)
            except Exception:
                pass
        # countdown finished: remove this auto task from the system FIRST, then start a fresh task
        if AUTO_STATE.get(uid, {}).get("task") is not me:
            return
        AUTO_STATE.pop(uid, None)
        if batch_temp.IS_BATCH.get(uid) == False or uid in BATCH_STATE:
            return                       # the user already started something else
        if not await db.has_unlimited_access(uid):
            try:
                await cd_msg.edit_text("<b>🔒 Auto-Continue Stopped</b>\n<i>Your premium is not active any more.</i>", parse_mode=enums.ParseMode.HTML)
            except Exception:
                pass
            return
        try:
            await cd_msg.edit_text(f"<b>🚀 Starting the next {count} contents...</b>\n<code>{_html.escape(link)}</code>", parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
        await process_links(client, message, kind, target, next_id, next_id + count - 1, batch_mode=True, base=base)
    except asyncio.CancelledError:
        return
    except Exception as e:
        logger.error(f"Auto-continue failed: {type(e).__name__}: {e}")
        if AUTO_STATE.get(uid, {}).get("task") is me:
            AUTO_STATE.pop(uid, None)
async def start_auto_continue(client, message, kind, target, next_id, count, base):
    uid = message.from_user.id
    stop_auto(uid)
    link = f"{base}{next_id}"
    try:
        cd_msg = await message.reply_text(
            "<b>🔄 Auto-Continue</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"<b>Next link:</b> <code>{_html.escape(link)}</code>\n"
            f"<b>Contents:</b> <code>{count}</code>\n\n"
            f"<b>⏱ Starting in:</b> <code>0s / {AUTO_DELAY}s</code>\n\n"
            "<i>Send /cancel to stop. Any other message or /batch also stops the auto start.</i>",
            parse_mode=enums.ParseMode.HTML
        )
    except Exception:
        return
    task = asyncio.create_task(_auto_continue(client, message, kind, target, next_id, count, base, cd_msg))
    AUTO_STATE[uid] = {"task": task, "msg": cd_msg, "next_link": link, "count": count}
_CANCEL_RE = re.compile(r"(?i)^(/cancel(@\w+)?|❌\s*cancel)$")
@Client.on_message(filters.private & filters.incoming, group=-5)
async def _auto_continue_watch(client: Client, message: Message):
    """Any message of the user (a link, /batch, a command...) stops a running auto-continue countdown.
    /cancel is handled by send_cancel (it also tells the user how to continue manually)."""
    uid = getattr(getattr(message, "from_user", None), "id", None)
    if uid is None or uid not in AUTO_STATE:
        return
    if _CANCEL_RE.match((message.text or "").strip()):
        return
    st = stop_auto(uid)
    if st:
        try:
            await st["msg"].edit_text("<b>🛑 Auto-Continue Stopped</b>\n<i>You sent a new message, so the automatic start was cancelled.</i>", parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
def get_message_type(msg):
    if getattr(msg, 'document', None): return "Document"
    if getattr(msg, 'video', None): return "Video"
    if getattr(msg, 'photo', None): return "Photo"
    if getattr(msg, 'audio', None): return "Audio"
    # --- Group content (voice notes, GIFs, stickers, round videos, polls ...) ---
    if getattr(msg, 'voice', None): return "Voice"
    if getattr(msg, 'video_note', None): return "VideoNote"
    if getattr(msg, 'animation', None): return "Animation"
    if getattr(msg, 'sticker', None): return "Sticker"
    if getattr(msg, 'poll', None): return "Poll"
    if getattr(msg, 'contact', None): return "Contact"
    if getattr(msg, 'venue', None): return "Venue"
    if getattr(msg, 'location', None): return "Location"
    if getattr(msg, 'dice', None): return "Dice"
    if getattr(msg, 'text', None): return "Text"
    return None
# message type -> attribute that holds the downloadable media
FILE_MEDIA_ATTR = {
    "Document": "document", "Video": "video", "Photo": "photo", "Audio": "audio",
    "Voice": "voice", "VideoNote": "video_note", "Animation": "animation", "Sticker": "sticker",
}
# types whose Telegram-side thumbnail we can reuse
THUMB_TYPES = ("Video", "Document", "Animation", "VideoNote", "Audio")
# messages that have no file: they are re-created by the bot, nothing to download
NON_FILE_TYPES = ("Poll", "Contact", "Venue", "Location", "Dice")
CAPTIONABLE_TYPES = ("Document", "Video", "Photo", "Audio", "Voice", "Animation")
def caption_override(template, msg):
    """Caption (HTML) for a post that is COPIED (not re-uploaded). None -> leave the post's own caption alone."""
    if not template or msg is None or getattr(msg, "empty", False):
        return None
    mtype = get_message_type(msg)
    if mtype not in CAPTIONABLE_TYPES:
        return None
    media = getattr(msg, FILE_MEDIA_ATTR[mtype], None)
    fname = getattr(media, "file_name", None) or ""
    size = humansize(getattr(media, "file_size", 0))
    return build_caption(template, original_html(msg), fname, size) or ""
async def copy_public_message(client, message, chat, msgid, dest=None):
    """Copy one post of a public channel/group. One retry on FloodWait / slow-mode.
    dest = target chat id from /setchat (None -> the user's own bot chat)."""
    kwargs = dict(chat_id=dest or message.chat.id, from_chat_id=chat, message_id=msgid)
    if not dest:
        kwargs["reply_to_message_id"] = message.id
    # no custom caption -> Telegram keeps the ORIGINAL caption; custom caption -> original + extra caption
    try:
        _tpl = await db.get_caption(message.from_user.id)
        if _tpl:
            _src = await client.get_messages(chat, msgid)
            _cap = caption_override(_tpl, _src)
            if _cap is not None:
                _cap, _is_html = fit_caption(_cap, 1024)
                kwargs["caption"] = _cap
                kwargs["parse_mode"] = enums.ParseMode.HTML if _is_html else enums.ParseMode.DISABLED
    except Exception as _e:
        logger.error(f"Custom caption for public copy skipped: {type(_e).__name__}: {_e}")
    try:
        return await client.copy_message(**kwargs)
    except Exception as e:
        if type(e).__name__ in ("FloodWait", "SlowmodeWait"):
            await asyncio.sleep(min(int(getattr(e, "value", 1)), 60) + 1)
            return await client.copy_message(**kwargs)
        raise
_ME_CACHE = {}
async def ensure_account_me(acc, user_data):
    """A Pyrogram client that was only connect()-ed (not start()-ed) has client.me = None.
    Uploading a file then crashes with: 'NoneType' object has no attribute 'is_premium'.
    Load (and cache) the account's own profile so uploads/downloads work."""
    if getattr(acc, "me", None) is not None:
        return
    me = _ME_CACHE.get(user_data)
    if me is None:
        try:
            me = await acc.get_me()
        except Exception as e:
            if type(e).__name__ in ("AuthKeyUnregistered", "AuthKeyInvalid", "SessionRevoked",
                                    "SessionExpired", "UserDeactivated", "UserDeactivatedBan"):
                raise      # the saved login is dead -> reported as "Authentication Failed"
            logger.error(f"Could not load the account profile: {e}")
            return
        _ME_CACHE[user_data] = me
    acc.me = me
# --------------------------------------------------------------------------------------
# Logged-in account pool.
# One connected account client is kept per user and REUSED for every message and every link.
# A brand-new client per message had to create a new auth key + auth.ExportAuthorization for each
# media data center again and again, which ends in "420 FLOOD_WAIT_X (auth.ExportAuthorization)".
# A reused client creates those media sessions once and keeps them.
# --------------------------------------------------------------------------------------
_ACC_POOL = {}        # uid -> {"acc", "key", "last", "busy"}
_ACC_IDLE = 1800      # keep the account connection (and its media sessions) for 30 idle minutes
_pool_lock = asyncio.Lock()
_reaper_task = None
_bg_tasks = set()
async def _close_account(acc):
    try:
        for ms in list(getattr(acc, "media_sessions", {}).values()):
            try:
                await ms.stop()
            except Exception:
                pass
        getattr(acc, "media_sessions", {}).clear()
    except Exception:
        pass
    try:
        await acc.disconnect()
    except Exception:
        pass
async def drop_account(uid):
    entry = _ACC_POOL.pop(uid, None)
    if entry:
        await _close_account(entry["acc"])
async def _reaper():
    while _ACC_POOL:
        await asyncio.sleep(60)
        now = time.time()
        for uid, e in list(_ACC_POOL.items()):
            if not e["busy"] and now - e["last"] > _ACC_IDLE:
                await drop_account(uid)
async def get_account(uid, user_data):
    """Connected, ready-to-use account client for this user (created once, then reused)."""
    global _reaper_task
    async with _pool_lock:
        entry = _ACC_POOL.get(uid)
        if entry and entry["key"] == user_data and getattr(entry["acc"], "is_connected", True):
            entry["last"] = time.time()
            return entry["acc"]
        if entry:
            await drop_account(uid)
        acc = Client(
            "saverestricted",
            session_string=user_data,
            api_hash=API_HASH,
            api_id=API_ID,
            in_memory=True,
            sleep_threshold=60,               # waits up to 60s are slept automatically
            max_concurrent_transmissions=20   # Turbo: more parallel chunks for private-channel down/upload
        )
        await acc.connect()
        try:
            await ensure_account_me(acc, user_data)
        except Exception:
            await _close_account(acc)
            raise
        _ACC_POOL[uid] = {"acc": acc, "key": user_data, "last": time.time(), "busy": False}
        if _reaper_task is None or _reaper_task.done():
            _reaper_task = asyncio.create_task(_reaper())
        return acc
def mark_account(uid, busy):
    entry = _ACC_POOL.get(uid)
    if entry:
        entry["busy"] = busy
        entry["last"] = time.time()
def _is_flood(e):
    return type(e).__name__ == "FloodWait"
def _flood_seconds(e):
    try:
        return int(getattr(e, "value", 0) or 0)
    except Exception:
        return 0
async def _delete_later(client, chat_id, message_id, delay=2):
    await asyncio.sleep(delay)
    try:
        await client.delete_messages(chat_id, message_id)
    except Exception:
        pass
async def _auto_wait(smsg, message, seconds):
    """Waits out a Telegram flood wait and then the task continues by itself (instead of stopping the whole batch).
    /cancel stops it at any moment."""
    uid = message.from_user.id
    end = time.time() + int(seconds) + 2
    last_edit = 0.0
    while True:
        left = end - time.time()
        if left <= 0:
            return
        if batch_temp.IS_BATCH.get(uid):
            raise Exception("Cancelled")
        if time.time() - last_edit >= 60:
            last_edit = time.time()
            try:
                await smsg.edit(
                    "<b>⏳ Telegram Flood Wait</b>\n"
                    f"<i>Telegram asked to wait</i> <b>{fmt_wait(int(left))}</b>.\n"
                    "<i>The task continues automatically after that. Send /cancel to stop it.</i>",
                    parse_mode=enums.ParseMode.HTML)
            except Exception:
                pass
        await asyncio.sleep(min(10, left))
async def find_user_side_message(acc, bot_username, bot_msg, attr):
    """A private chat has different message ids for the two sides, so the id the bot got is NOT the id
    the user's account sees. Find the same file in the account's own chat with the bot."""
    want = getattr(getattr(bot_msg, attr, None), "file_unique_id", None)
    newest_same_type = None
    for attempt in range(6):
        newest_same_type = None
        async for m in acc.get_chat_history(bot_username, limit=15):
            media = getattr(m, attr, None)
            if not media:
                continue
            if newest_same_type is None:
                newest_same_type = m
            if want and getattr(media, "file_unique_id", None) == want:
                return m.id
        await asyncio.sleep(1)
    try:
        # photos can carry a different unique id: accept the newest fresh item of the same type
        if newest_same_type is not None and abs(time.time() - newest_same_type.date.timestamp()) < 60:
            return newest_same_type.id
    except Exception:
        pass
    return None
async def upload_then_forward(client, acc, message, dest_id, do_send, msg_type, as_user):
    """Target chat is set. Everything is done by the BOT first:
       1) the BOT uploads the file into the user's own bot chat (progress is shown there),
       2) 2 seconds later it is forwarded into the target chat  - As Bot: the bot copies it (server side, no 2nd upload)
                                                                 - As User: the logged-in account copies it,
       3) 2 seconds after the forward the bot's copy in the bot chat is deleted automatically.
       The user's account never downloads / uploads a file here. Target-chat problems are raised to the caller."""
    attr = FILE_MEDIA_ATTR[msg_type]
    bot_msg = await do_send(client, message.chat.id, disable_notification=True)
    if not bot_msg:
        raise RuntimeError("The bot upload did not return a message.")
    try:
        await asyncio.sleep(2)
        if not as_user:
            for _try in (1, 2):
                try:
                    await client.copy_message(dest_id, message.chat.id, bot_msg.id)
                    break
                except Exception as e:
                    if _is_flood(e) and _try == 1 and _flood_seconds(e) <= 120:
                        await asyncio.sleep(_flood_seconds(e) + 1)
                        continue
                    raise
        else:
            username = getattr(getattr(client, "me", None), "username", None)
            if not username:
                username = getattr(await client.get_me(), "username", None)
            if not username:
                raise RuntimeError("Could not read the bot username for the As User forward.")
            user_msg_id = await find_user_side_message(acc, username, bot_msg, attr)
            if not user_msg_id:
                raise RuntimeError("Could not find the uploaded file in your account's chat with the bot (As User forward).")
            for _try in (1, 2):
                try:
                    await acc.copy_message(dest_id, username, user_msg_id)
                    break
                except Exception as e:
                    if _is_flood(e) and _try == 1 and _flood_seconds(e) <= 120:
                        await asyncio.sleep(_flood_seconds(e) + 1)
                        continue
                    raise
    finally:
        # delete the bot's copy 2 seconds after the forward (also when the forward failed)
        t = asyncio.create_task(_delete_later(client, message.chat.id, bot_msg.id, 2))
        _bg_tasks.add(t)
        t.add_done_callback(_bg_tasks.discard)
async def probe_message(client, chat, msgid):
    """What does the BOT see at this id?  Returns:
       "ok"      -> a real message (bot can read this chat)
       "service" -> a real service message (joined / pinned / topic created ...)
       "empty"   -> Telegram returned an empty message. IMPORTANT: for a group the bot has NOT
                    joined this also means "bot is not allowed to read it", so it is NOT
                    proof that the message was deleted.
       "error"   -> the bot cannot access the chat at all
    """
    try:
        m = await client.get_messages(chat, msgid)
    except Exception:
        return "error"
    if m is None or getattr(m, "empty", False):
        return "empty"
    if getattr(m, "service", None):
        return "service"
    return "ok"
async def send_non_file_message(client, chat_id, msg, msg_type):
    """Re-create poll / contact / location / venue / dice messages."""
    try:
        if msg_type == "Poll":
            poll = msg.poll
            options = [str(o.text) for o in poll.options]
            try:
                kwargs = dict(is_anonymous=poll.is_anonymous, allows_multiple_answers=bool(poll.allows_multiple_answers))
                if str(getattr(poll.type, "name", poll.type)).upper() == "QUIZ" and poll.correct_option_id is not None:
                    kwargs.update(type=poll.type, correct_option_id=poll.correct_option_id)
                await client.send_poll(chat_id, str(poll.question), options, **kwargs)
            except Exception:
                # quiz without a known answer etc. -> keep the content as plain text
                txt = f"📊 {_html.escape(str(poll.question))}\n" + "\n".join(f"• {_html.escape(o)}" for o in options)
                await client.send_message(chat_id, txt, parse_mode=enums.ParseMode.HTML)
        elif msg_type == "Contact":
            c = msg.contact
            await client.send_contact(chat_id, c.phone_number, c.first_name, last_name=c.last_name, vcard=c.vcard)
        elif msg_type == "Venue":
            v = msg.venue
            await client.send_venue(chat_id, v.location.latitude, v.location.longitude, v.title, v.address)
        elif msg_type == "Location":
            await client.send_location(chat_id, msg.location.latitude, msg.location.longitude)
        elif msg_type == "Dice":
            await client.send_dice(chat_id, emoji=msg.dice.emoji)
        return True
    except Exception as e:
        logger.error(f"Non-file message ({msg_type}) could not be sent: {e}")
        raise
# --------------------------------------------------------
# Robust Telegram link parser (public / private / batch)
# Handles links even when surrounded by extra text/spaces,
# a trailing "?single", and BOTH private link formats:
#   https://t.me/c/<channel_id>/<msg_id>
#   https://t.me/c/<channel_id>/<topic_id>/<msg_id>  (forum/topic groups)
# The old code split on "/" by fixed index, which broke (and got
# silently ignored) the moment the link had extra text around it
# or wasn't in the exact expected shape.
# --------------------------------------------------------
TME_PRIVATE_RE = re.compile(r"https?://t\.me/c/(\d+)(?:/\d+)?/(\d+)(?:-(\d+))?")
TME_BATCH_RE = re.compile(r"https?://t\.me/b/([A-Za-z0-9_]+)/(\d+)(?:-(\d+))?")
TME_PUBLIC_RE = re.compile(r"https?://t\.me/([A-Za-z0-9_]+)(?:/\d+)?/(\d+)(?:-(\d+))?")
def parse_telegram_link(text):
    """
    Finds a Telegram post link anywhere inside `text` and returns
    (kind, target, from_id, to_id):
      kind:   "private" | "batch" | "public" | None
      target: chat_id (int, already "-100"-prefixed) for private,
              or username (str) for public/batch
    Returns (None, None, None, None) if no recognizable link is found.
    """
    # Range links (a-b) are closed: the end id is ignored, one link = one post. Bulk = /batch (Premium).
    m = TME_PRIVATE_RE.search(text)
    if m:
        channel_id = int("-100" + m.group(1))
        from_id = int(m.group(2))
        return "private", channel_id, from_id, from_id
    m = TME_BATCH_RE.search(text)
    if m:
        from_id = int(m.group(2))
        return "batch", m.group(1), from_id, from_id
    m = TME_PUBLIC_RE.search(text)
    if m and m.group(1) not in ("c", "b"):
        from_id = int(m.group(2))
        return "public", m.group(1), from_id, from_id
    return None, None, None, None
_RANGE_RE = re.compile(r"https?://t\.me/\S*?/\d+-\d+")
def link_has_range(text):
    return bool(_RANGE_RE.search(text or ""))
def link_base(text):
    """The link without the final message id: https://t.me/TeamNawaab/65 -> https://t.me/TeamNawaab/
    (keeps topic ids of forum groups: https://t.me/c/123/5/77 -> https://t.me/c/123/5/)"""
    for rx in (TME_PRIVATE_RE, TME_BATCH_RE, TME_PUBLIC_RE):
        m = rx.search(text or "")
        if m:
            full = m.group(0)
            return full[: full.rfind("/") + 1]
    return None
async def downstatus(client, statusfile, message, chat):
    while not os.path.exists(statusfile):
        await asyncio.sleep(3)
    while os.path.exists(statusfile):
        try:
            with open(statusfile, "r", encoding='utf-8') as downread:
                txt = downread.read()
            await client.edit_message_text(chat, message.id, f"{txt}")
            await asyncio.sleep(5)
        except:
            await asyncio.sleep(5)
async def upstatus(client, statusfile, message, chat):
    while not os.path.exists(statusfile):
        await asyncio.sleep(3)
    while os.path.exists(statusfile):
        try:
            with open(statusfile, "r", encoding='utf-8') as upread:
                txt = upread.read()
            await client.edit_message_text(chat, message.id, f"{txt}")
            await asyncio.sleep(5)
        except:
            await asyncio.sleep(5)
def progress(current, total, message, type):
    if batch_temp.IS_BATCH.get(message.from_user.id):
        raise Exception("Cancelled")
    if not hasattr(progress, "cache"):
        progress.cache = {}
   
    now = time.time()
    task_id = f"{message.id}{type}"
    last_time = progress.cache.get(task_id, 0)
   
    if not hasattr(progress, "start_time"):
        progress.start_time = {}
    if task_id not in progress.start_time:
        progress.start_time[task_id] = now
       
    if (now - last_time) > 5 or current == total:
        try:
            percentage = current * 100 / total
            speed = current / (now - progress.start_time[task_id]) if (now - progress.start_time[task_id]) > 0 else 0
            eta = (total - current) / speed if speed > 0 else 0
            elapsed = now - progress.start_time[task_id]
           
            filled_length = int(percentage / 5)
            bar = '█' * filled_length + ' ' * (20 - filled_length)
           
            status = script.PROGRESS_BAR.format(
                bar=bar,
                percentage=percentage,
                current=humanbytes(current),
                total=humanbytes(total),
                speed=humanbytes(speed),
                elapsed=TimeFormatter(elapsed * 1000),
                eta=TimeFormatter(eta * 1000)
            )
           
            with open(f'{message.id}{type}status.txt', "w", encoding='utf-8') as fileup:
                fileup.write(status)
               
            progress.cache[task_id] = now
           
            if current == total:
                progress.start_time.pop(task_id, None)
                progress.cache.pop(task_id, None)
        except:
            pass
@Client.on_message(filters.command(["start"]))
async def send_start(client: Client, message: Message):
    if not await db.is_user_exist(message.from_user.id):
        await db.add_user(message.from_user.id, message.from_user.first_name)
    try:
        await message.react(emoji=random.choice(REACTIONS), big=True)
    except:
        pass
    apis = ["https://api.waifu.pics/sfw/waifu", "https://nekos.life/api/v2/img/waifu"]
    api_url = random.choice(apis)
    try:
        response = requests.get(api_url)
        response.raise_for_status()
        photo_url = response.json()["url"]
    except Exception as e:
        logger.error(f"Failed to fetch image from API: {e}")
        photo_url = "https://graph.org/file/96f7e50b37c6bd4dc5071-5eadeaf54110b8c34a.jpg"
    buttons = [
        [
            InlineKeyboardButton("💎 Buy Premium", callback_data="buy_premium"),
            InlineKeyboardButton("🆘 Help & Guide", callback_data="help_btn")
        ],
        [
            InlineKeyboardButton("⚙️ Settings Panel", callback_data="settings_btn"),
            InlineKeyboardButton("ℹ️ About Bot", callback_data="about_btn")
        ],
        [
            InlineKeyboardButton(f'📢 {CHANNEL_NAME}', url=CHANNEL_LINK),
            InlineKeyboardButton('👨‍💻 Developers', url=OWNER_LINK)
        ]
    ]
    reply_markup = InlineKeyboardMarkup(buttons)
    bot = await client.get_me()
    await client.send_photo(
        chat_id=message.chat.id,
        photo=photo_url,
        caption=script.START_TXT.format(message.from_user.mention, bot.username, bot.first_name),
        reply_markup=reply_markup,
        reply_to_message_id=message.id,
        parse_mode=enums.ParseMode.HTML
    )
@Client.on_message(filters.command(["help"]))
async def send_help(client: Client, message: Message):
    buttons = [[InlineKeyboardButton("❌ Close Menu", callback_data="close_btn")]]
    await client.send_message(
        chat_id=message.chat.id,
        text=script.HELP_TXT,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode=enums.ParseMode.HTML
    )
@Client.on_message(filters.command(["plan", "myplan", "premium"]))
async def send_plan(client: Client, message: Message):
    buttons = [
        [InlineKeyboardButton("📸 Send Payment Proof", url=OWNER_LINK)],
        [InlineKeyboardButton("❌ Close Menu", callback_data="close_btn")]
    ]
    await client.send_photo(
        chat_id=message.chat.id,
        photo=SUBSCRIPTION,
        caption=script.PREMIUM_TEXT,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode=enums.ParseMode.HTML
    )
# Handles /cancel AND the "❌ Cancel" keyboard button when no login is in progress
# (e.g. the keyboard stayed on screen after a restart). Login cancelling itself lives in session.py.
@Client.on_message(filters.command(["cancel"]) | (filters.private & filters.regex(r"(?i)^❌\s*cancel$")))
async def send_cancel(client: Client, message: Message):
    user_id = message.from_user.id
    auto = stop_auto(user_id)
    if auto is not None:
        # the 11-second auto-continue countdown was running
        try:
            await auto["msg"].edit_text("<b>🛑 Auto-Continue Cancelled</b>", parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
        return await message.reply_text(
            "<b>Cancelled ✖️</b>\n<i>The automatic start was stopped.</i>\n\n"
            "<b>To continue manually, send /batch and then this link:</b>\n"
            f"<code>{_html.escape(auto['next_link'])}</code>",
            parse_mode=enums.ParseMode.HTML,
            reply_markup=ReplyKeyboardRemove()
        )
    if BATCH_STATE.pop(user_id, None) is not None:
        # /batch was waiting for a link or a number
        return await message.reply_text(
            "<b>Cancelled ✖️</b>\n<i>Don't worry, use /Batch again for bulk downloading.</i>",
            parse_mode=enums.ParseMode.HTML,
            reply_markup=ReplyKeyboardRemove()
        )
    was_running = batch_temp.IS_BATCH.get(user_id) == False
    batch_temp.IS_BATCH[user_id] = True
    await message.reply_text(
        "❌ Batch Process Cancelled Successfully." if was_running else "ℹ️ Nothing to cancel right now.",
        reply_markup=ReplyKeyboardRemove()
    )
async def settings_panel(client, callback_query):
    """
    Renders the Settings Menu with professional layout.
    """
    user_id = callback_query.from_user.id
    is_premium = await db.check_premium(user_id)
    badge = "💎 Premium Member" if is_premium else "👤 Standard User"
   
    buttons = InlineKeyboardMarkup([
        [InlineKeyboardButton("📜 Command List", callback_data="cmd_list_btn")],
        [InlineKeyboardButton("📊 Usage Stats", callback_data="user_stats_btn")],
        [InlineKeyboardButton("🗑 Dump Chat Settings", callback_data="dump_chat_btn")],
        [InlineKeyboardButton("🖼 Manage Thumbnail", callback_data="thumb_btn")],
        [InlineKeyboardButton("📝 Edit Caption", callback_data="caption_btn")],
        [InlineKeyboardButton("⬅️ Return to Home", callback_data="start_btn")]
    ])
   
    text = f"<b>⚙️ Settings Dashboard</b>\n\n<b>Account Status:</b> {badge}\n<b>User ID:</b> <code>{user_id}</code>\n\n<i>Customize and manage your bot preferences below for an optimized experience:</i>"
   
    await callback_query.edit_message_caption(
        caption=text,
        reply_markup=buttons,
        parse_mode=enums.ParseMode.HTML
    )
@Client.on_message(filters.text & filters.private & ~filters.regex("^/"))
async def save(client: Client, message: Message):
    if message.from_user.id in BATCH_STATE:
        # the user is inside /batch: this text is the starting link or the number of contents
        from Nawaab.batch import handle_batch_input
        return await handle_batch_input(client, message)
    if "https://t.me/" in message.text:
       
        is_limit_reached = await db.check_limit(message.from_user.id)
        if is_limit_reached:
            btn = InlineKeyboardMarkup([[InlineKeyboardButton("💎 Upgrade to Premium", callback_data="buy_premium")]])
            return await message.reply_photo(
                photo=SUBSCRIPTION,
                caption=script.LIMIT_REACHED,
                reply_markup=btn,
                parse_mode=enums.ParseMode.HTML
            )
       
        if batch_temp.IS_BATCH.get(message.from_user.id) == False:
            return await message.reply_text("<b>⚠️ A Task is Currently Processing.</b>\n<i>Please wait for completion or use /cancel to stop.</i>", parse_mode=enums.ParseMode.HTML)
        if link_has_range(message.text):
            return await message.reply_text(
                "<b>🚫 Range Links Are Closed</b>\n\n"
                "<i>Send ONE post link at a time, e.g.</i> <code>https://t.me/channel/123</code>\n\n"
                "<b>Need bulk downloading?</b> Use /batch <i>(Premium)</i> - send the starting link and "
                "how many contents you want (up to 100).",
                parse_mode=enums.ParseMode.HTML
            )
        kind, target, fromID, toID = parse_telegram_link(message.text)
        if kind is None:
            batch_temp.IS_BATCH[message.from_user.id] = True
            return await message.reply_text(
                "<b>⚠️ Link Not Recognized</b>\n\n"
                "<i>Please send a valid Telegram post link, e.g.</i>\n"
                "<code>https://t.me/channel/123</code>\n"
                "<code>https://t.me/c/1234567890/123</code>",
                parse_mode=enums.ParseMode.HTML
            )
        await process_links(client, message, kind, target, fromID, toID)
async def process_links(client: Client, message: Message, kind, target, fromID, toID, batch_mode=False, base=None):
    """Runs one link (fromID == toID) or, for /batch, fromID..toID. Shared by save() and /batch."""
    uid = message.from_user.id
    # ---------- Target chat (/setchat): content goes THERE, progress/errors stay in this bot chat ----------
    dest_chat = None
    dest_title = None
    fwd_mode = None        # "bot" | "user" (only when a target chat is set)
    try:
        dump_id = await db.get_dump_chat(uid)
    except Exception:
        dump_id = None
    if dump_id:
        fwd_mode = await db.get_forward_mode(uid)
        if fwd_mode not in ("bot", "user"):
            if batch_mode:
                return await message.reply_text(
                    "<b>📤 Choose Forwarding Mode First</b>\n\n"
                    "<i>Your target chat is set but no forwarding mode is chosen. Use /setforwarding "
                    "(As Bot / As User), then send /batch again.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
            # first time with a target chat: ask how to forward (saved globally, change with /setforwarding)
            waiting = pending_forward.get(uid)
            if waiting is not None and time.time() - waiting["ts"] > 600:
                waiting = None      # the old question is stale (10+ min): ask again
            if waiting is not None:
                if len(waiting["msgs"]) < 10:
                    waiting["msgs"].append(message)
                return await message.reply_text(
                    "<b>⏳ Waiting for your choice</b>\n<i>Tap <b>As Bot</b> or <b>As User</b> on the question above. "
                    "This link will be processed right after.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
            pending_forward[uid] = {"ts": time.time(), "msgs": [message]}
            return await message.reply_text(FWD_ASK, reply_markup=fwd_buttons("fwdp"), parse_mode=enums.ParseMode.HTML)
        if fwd_mode == "bot":
            pre = await preflight(client, dump_id)
            who_txt = "the bot"
        else:
            user_session = await db.get_session(uid)
            if user_session is None:
                return await message.reply_text(
                    "<b>🔒 Login Required For \"As User\"</b>\n"
                    "━━━━━━━━━━━━━━━━━━\n"
                    "<i>Your forwarding mode is As User, but you are not logged in.</i>\n\n"
                    "<i>Use /login, or switch with /setforwarding.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
            pre = await user_preflight(uid, user_session, dump_id)
            who_txt = "your account"
        if not pre["ok"]:
            reasons = "\n".join(f"• {_html.escape(x)}" for x in pre["problems"]) or "• The target chat is not reachable."
            return await message.reply_text(
                f"<b>❌ Cannot Forward ({mode_label(fwd_mode)})</b>\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"<b>Chat ID:</b> <code>{dump_id}</code>\n\n"
                f"{reasons}\n\n"
                f"<i>Nothing was forwarded. Make sure {who_txt} is an admin there with 'Post Messages', "
                "then send the link again. You can also switch with /setforwarding, use /setchat to pick another chat, "
                "or /setchat clear to receive files here.</i>",
                parse_mode=enums.ParseMode.HTML
            )
        dest_chat = pre["chat_id"]
        dest_title = pre["title"] or str(dest_chat)
    as_user_mode = fwd_mode == "user" and dest_chat is not None
    batch_temp.IS_BATCH[uid] = False
    is_private_link = kind == "private"
    is_public_link = kind == "public"
    total = toID - fromID + 1
    delivered = 0          # really delivered
    failed = 0             # tried but failed
    skipped = 0            # deleted / service messages
    notified = False       # an error / info message was already shown to the user
    bot_can_read = False   # the bot itself can read this public chat (so "empty" = really deleted)
    errors = []            # short reasons for the final summary (target-chat mode)
    stop_reason = None
    files_since_pause = 0  # files handled since the last flood-protection pause
    cur = fromID
    status = None
    last_edit = 0.0
    def status_text(head, done):
        where = (f"<b>Target:</b> {_html.escape(str(dest_title))}\n"
                 f"<b>Mode:</b> {mode_label(fwd_mode)}\n") if dest_chat else ""
        return (
            f"<b>{head}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"{where}"
            f"<b>Progress:</b> <code>{done}/{total}</code>\n"
            f"<b>✅ Forwarded:</b> <code>{delivered}</code>   "
            f"<b>❌ Failed:</b> <code>{failed}</code>   "
            f"<b>⏭ Skipped:</b> <code>{skipped}</code>"
        )
    async def refresh(text, force=False):
        nonlocal last_edit
        if status is None:
            return
        now = time.time()
        if not force and now - last_edit < 3:
            return
        last_edit = now
        try:
            await status.edit_text(text, parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
    if dest_chat or batch_mode:
        status = await message.reply_text(status_text("📦 Batch Started" if batch_mode else "📤 Forwarding Started", 0), parse_mode=enums.ParseMode.HTML)
    for msgid in range(fromID, toID + 1):
        cur = msgid
        state = None
        if batch_temp.IS_BATCH.get(uid):
            break
        if status is not None:
            if batch_mode:
                await refresh(status_text("📦 Batch Downloading...", msgid - fromID + 1))     # 1/200, 2/200 ...
            else:
                await refresh(status_text("📤 Forwarding...", msgid - fromID))
        if is_public_link and not as_user_mode:
            # Public channel OR public group (users' messages + anonymous/"as group" messages)
            sent = None
            try:
                sent = await copy_public_message(client, message, target, msgid, dest_chat)
            except Exception as e:
                if _is_flood(e) and _flood_seconds(e) > 90:
                    stop_reason = explain_error(e)
                    notified = True
                    if not dest_chat:
                        await message.reply_text(f"<b>⏳ Telegram Flood Wait</b>\n<i>Please try again in {fmt_wait(_flood_seconds(e))}.</i>", parse_mode=enums.ParseMode.HTML)
                    break
                kind_ = dest_error_kind(e) if dest_chat else None
                if kind_ == "fatal":
                    stop_reason = explain_error(e)
                    break
                if kind_ == "content":
                    failed += 1
                    errors.append(f"#{msgid}: {explain_error(e)}")
                    continue
            if sent:
                bot_can_read = True
                delivered += 1
                await db.add_traffic(uid)
                await asyncio.sleep(1)
                continue
            state = await probe_message(client, target, msgid)
            if state == "service":
                skipped += 1
                continue                     # real service message: nothing to forward
            if state == "ok":
                bot_can_read = True          # readable but not copyable (protected) -> login flow below
            elif state == "empty" and bot_can_read:
                skipped += 1
                continue                     # bot reads this chat fine, so this id is really deleted
            elif state in ("empty", "error") and not bot_can_read:
                # A public CHANNEL is always readable by the bot, so an empty id there is simply a deleted post:
                # no login / join needed. (Only private channels and groups need the account.)
                try:
                    _c = await client.get_chat(target)
                    if str(getattr(_c.type, "name", _c.type)).upper() == "CHANNEL":
                        bot_can_read = True
                        skipped += 1
                        continue
                except Exception:
                    pass
            # "empty" first-time / "error": the bot cannot read this chat (typical for groups the
            # bot has not joined) -> let the logged-in account fetch it (download & upload flow)
        result = "need_login"
        if state == "ok" and not as_user_mode:
            # The bot can read this public chat (the copy was just blocked, e.g. protected content):
            # the BOT downloads + uploads it itself. No login, no join needed.
            result = await handle_restricted_content(
                client, None, message, target, msgid, dest_chat, errors, as_user=False, copy_first=False
            )
        if result == "need_login":
            user_data = await db.get_session(uid)
            if user_data is None:
                await message.reply(
                    "<b>🔒 Authentication Required</b>\n\n"
                    "<i>Access to this content requires login.</i>\n"
                    "<i>Use /login to securely authorize your account.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
                notified = True
                stop_reason = "Login required to read this content. Use /login."
                break
            try:
                acc = await get_account(uid, user_data)     # reused connection (no new session per message)
            except Exception as e:
                await message.reply(f"<b>❌ Authentication Failed</b>\n\n<i>Your session may have expired. Please /logout and /login again.</i>\n<code>{e}</code>", parse_mode=enums.ParseMode.HTML)
                notified = True
                stop_reason = "Your login session is not valid. Use /logout and /login again."
                break
            mark_account(uid, True)
            try:
                result = await handle_restricted_content(
                    client, acc, message, target, msgid, dest_chat, errors,
                    as_user=as_user_mode, copy_first=(as_user_mode and is_public_link)
                )
            finally:
                mark_account(uid, False)
        if result is True:
            delivered += 1
        elif result in ("notified", "failed"):
            failed += 1
            notified = notified or result == "notified"
        elif result is False:
            failed += 1
            notified = True
            stop_reason = errors[-1].split(": ", 1)[-1] if errors else "Stopped because of an error."
            if "login session is no longer valid" in stop_reason:
                await drop_account(uid)     # dead session: do not keep the connection
            break  # chat itself is not reachable / target cannot be written: stop instead of repeating the same error
        else:
            skipped += 1
        if result is not None:
            # a file was really downloaded + uploaded (As Bot or As User): after every 3 files wait 3 seconds
            files_since_pause += 1
            if files_since_pause >= BATCH_PAUSE_EVERY:
                files_since_pause = 0
                await asyncio.sleep(BATCH_PAUSE_SECONDS)
        await asyncio.sleep(1)  # Turbo: shorter gap between consecutive saves
    else:
        cur = toID + 1
    was_cancelled = batch_temp.IS_BATCH.get(uid) is True and stop_reason is None
    batch_temp.IS_BATCH[uid] = True      # this task is finished and removed from the system (no "still running" flag)
    auto_next = bool(batch_mode and base and not stop_reason and not was_cancelled and delivered > 0)
    done = min(max(cur - fromID, 0), total)
    if status is not None:
        if stop_reason:
            head = "❌ Forwarding Stopped"
        elif was_cancelled:
            head = "🛑 Forwarding Cancelled"
        elif failed and not delivered:
            head = "❌ Forwarding Failed"
        elif failed:
            head = "⚠️ Forwarding Finished With Errors"
        elif delivered:
            head = "✅ Forwarding Complete"
        else:
            head = "ℹ️ Nothing To Forward"
        if batch_mode:
            head = head.replace("Forwarding", "Batch")
        text = status_text(head, done)
        if stop_reason:
            text += f"\n\n<b>Reason:</b> <i>{_html.escape(stop_reason)}</i>"
        if errors:
            text += "\n\n<b>Errors:</b>\n" + "\n".join(f"• <code>{_html.escape(e)[:200]}</code>" for e in errors[:5])
            if len(errors) > 5:
                text += f"\n<i>...and {len(errors) - 5} more</i>"
        if not delivered and not failed and not stop_reason and not was_cancelled:
            text += ("\n\n<i>This link has no content: the message was deleted, or it is only a service / "
                     "topic-header message. Send a message link like</i> <code>https://t.me/group/1362</code> "
                     "<i>or</i> <code>https://t.me/group/1359/1362</code>")
        if batch_mode and base:
            if stop_reason or was_cancelled:
                text += (f"\n\n<b>▶️ To continue, send /batch and then this link:</b>\n"
                         f"<code>{_html.escape(base)}{cur}</code>")
            elif auto_next:
                text += (f"\n\n<b>✅ {total}/{total} - All done!</b>\n"
                         f"<b>🔄 Auto-continue is ON:</b> the next {total} contents start automatically in {AUTO_DELAY} seconds from this link:\n"
                         f"<code>{_html.escape(base)}{toID + 1}</code>\n"
                         "<i>Send /cancel to stop. You can also send another link or /batch to take over.</i>")
            else:
                text += (f"\n\n<b>✅ {total}/{total} - All done!</b>\n"
                         "<i>To extract more content send /batch again, then this link:</i>\n"
                         f"<code>{_html.escape(base)}{toID + 1}</code>")
        await refresh(text, force=True)
    elif delivered == 0 and not notified and not was_cancelled:
        # never stay silent
        try:
            await message.reply_text(
                "<b>ℹ️ Nothing to Save Here</b>\n\n"
                "<i>This link has no content: the message was deleted, or it is only a service / "
                "topic-header message (in forum groups the number right after the group name can be a topic id).</i>\n\n"
                "<b>Send a message link instead:</b>\n"
                "<code>https://t.me/group/1362</code>\n"
                "<code>https://t.me/group/1359/1362</code> <i>(topic 1359, message 1362)</i>",
                parse_mode=enums.ParseMode.HTML
            )
        except Exception:
            pass
    if auto_next:
        await start_auto_continue(client, message, kind, target, toID + 1, total, base)
class _BotAsAccount:
    """Lets handle_restricted_content run with the BOT only (public chats the bot can read: no login needed)."""
    def __init__(self, client):
        self._c = client
        self.me = getattr(client, "me", None)
    async def get_messages(self, *a, **k):
        return await self._c.get_messages(*a, **k)
    async def get_chat(self, *a, **k):
        return await self._c.get_chat(*a, **k)
    async def download_media(self, *a, **k):
        return await self._c.download_media(*a, **k)
async def handle_restricted_content(client: Client, acc, message: Message, chat_target, msgid, dest=None, report=None, as_user=False, copy_first=False):
    """Download with the BOT (logged-in account only as fallback for chats the bot cannot read) and upload with the BOT.
    dest   -> target chat id from /setchat (content goes there; progress stays in the user's chat)
    as_user -> the UPLOAD is made by the logged-in account (acc) instead of the bot (downloads/progress are the same)
    copy_first -> (as_user + public link) try a direct copy with the account before download & upload
    report -> list that receives short error reasons
    Returns: True delivered | False fatal (stop the range) | "notified" failed + user was told |
             "failed" failed (recorded in report) | None nothing to send (deleted / service) |
             "need_login" (acc=None only) the bot cannot download it itself -> retry with the logged-in account"""
    bot_only = acc is None            # public chat the bot can read: no login / account needed
    if bot_only:
        acc = _BotAsAccount(client)
    dest_id = dest or message.chat.id
    actor = "user" if (as_user and dest) else "bot"
    sender = acc if actor == "user" else client      # who posts into the target chat
    def _note(reason):
        if report is not None:
            report.append(f"#{msgid}: {reason}")
    async def _fail(e):
        reason = explain_error(e, actor)
        _note(reason)
        fatal = bool(dest) and dest_error_kind(e, True) == "fatal"
        if not dest:
            try:
                await client.send_message(
                    message.chat.id,
                    f"<b>❌ Could not send message #{msgid}</b>\n<code>{_html.escape(reason)[:300]}</code>",
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                pass
            return "notified"
        return False if fatal else "failed"
    try:
        msg: Message = await acc.get_messages(chat_target, msgid)
    except Exception as e:
        # Turbo/private-channel fix: a fresh userbot session often hasn't
        # cached this chat's peer yet, which used to fail silently
        # (PEER_ID_INVALID) and make the bot look like it "ignored" the
        # link. Force-resolve the chat once, then retry before giving up.
        try:
            await acc.get_chat(chat_target)
            msg = await acc.get_messages(chat_target, msgid)
        except Exception as e2:
            logger.error(f"Error fetching message: {e2}")
            try:
                await client.send_message(
                    message.chat.id,
                    "<b>❌ Unable to Fetch This Message</b>\n\n"
                    "<i>Make sure your logged-in account (/login) is a member "
                    "of this private channel/group and the link is correct.</i>\n"
                    f"<code>{e2}</code>",
                    reply_to_message_id=message.id,
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                pass
            _note("The source chat is not accessible with your logged-in account.")
            return False
    # Deleted messages and service messages (joined / pinned / title changed ...) have no content
    if msg.empty or getattr(msg, "service", None):
        return
   
    msg_type = get_message_type(msg)
    if not msg_type:
        return
    if actor == "user":
        known = acc.__dict__.setdefault("_nawaab_known_chats", set())
        if dest_id not in known:
            try:
                await acc.get_chat(dest_id)     # lets the account's session know the target chat before it posts
                known.add(dest_id)
            except Exception:
                pass
    if copy_first and actor == "user":
        # public chat + As User: a direct copy by the account is the fastest "forward"
        try:
            _copy_kw = {}
            _tpl = await db.get_caption(message.from_user.id)
            if _tpl:
                _cap = caption_override(_tpl, msg)
                if _cap is not None:
                    _lim = 4096 if getattr(getattr(acc, "me", None), "is_premium", False) else 1024
                    _cap, _is_html = fit_caption(_cap, _lim)
                    _copy_kw = dict(caption=_cap, parse_mode=enums.ParseMode.HTML if _is_html else enums.ParseMode.DISABLED)
            copied = await msg.copy(dest_id, **_copy_kw)
            if copied:
                await db.add_traffic(message.from_user.id)
                return True
        except Exception as e:
            if dest_error_kind(e, True) in ("fatal", "content"):
                return await _fail(e)
            # protected / not copyable -> normal download & upload below
    file_size = 0
    if msg_type in FILE_MEDIA_ATTR:
        file_size = int(getattr(getattr(msg, FILE_MEDIA_ATTR[msg_type], None), "file_size", 0) or 0)
   
    if file_size > FREE_LIMIT_SIZE:
        if not await db.has_unlimited_access(message.from_user.id):
            btn = InlineKeyboardMarkup([[InlineKeyboardButton("💎 Upgrade to Premium", callback_data="buy_premium")]])
            await client.send_message(
                message.chat.id,
                script.SIZE_LIMIT,
                reply_markup=btn,
                parse_mode=enums.ParseMode.HTML
            )
            return "notified"
    if msg_type == "Text":
        try:
            await sender.send_message(dest_id, msg.text, entities=msg.entities, parse_mode=enums.ParseMode.HTML)
            return True
        except Exception as e:
            return await _fail(e)
    if msg_type in NON_FILE_TYPES:
        try:
            await send_non_file_message(sender, dest_id, msg, msg_type)
            return True
        except Exception as e:
            return await _fail(e)
    await db.add_traffic(message.from_user.id)
    smsg = await client.send_message(message.chat.id, '<b>⬇️ Starting Download...</b>', reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)
   
    temp_dir = f"downloads/{message.id}"
    if not os.path.exists(temp_dir): os.makedirs(temp_dir)
    try:
        asyncio.create_task(downstatus(client, f'{message.id}downstatus.txt', smsg, message.chat.id))
       
        file = None
        via_bot = False
        bot_src = None
        uid_ = message.from_user.id
        # 1) The BOT downloads it itself whenever it can read this chat: the user's account is not touched,
        #    so there is no cross-data-center download for the account and no ExportAuthorization flood wait.
        if _bot_can_try(chat_target):
            try:
                bot_src = await client.get_messages(chat_target, msgid)
                if (not bot_src) or getattr(bot_src, "empty", False) or get_message_type(bot_src) != msg_type:
                    bot_src = None
                    _bot_mark_bad(chat_target)
            except Exception:
                bot_src = None
                _bot_mark_bad(chat_target)
        if bot_src is not None:
            try:
                file = await client.download_media(bot_src, file_name=f"{temp_dir}/", progress=progress, progress_args=[message, "down"])
                via_bot = bool(file)
            except Exception as be:
                if batch_temp.IS_BATCH.get(uid_) or "Cancelled" in str(be):
                    raise
                logger.info(f"Bot could not download #{msgid} itself, using the logged-in account: {type(be).__name__}")
                file = None
                _bot_mark_bad(chat_target)
        # 2) Fallback (private channels / groups the bot is not in): the account only DOWNLOADS (it never uploads).
        #    A Telegram flood wait is waited out automatically and the task continues.
        if not file and bot_only:
            # the bot could not download this one itself -> the caller asks for the login (account fallback)
            if os.path.exists(temp_dir): shutil.rmtree(temp_dir)
            try:
                await smsg.delete()
            except Exception:
                pass
            return "need_login"
        if not file:
            for _attempt in range(8):
                try:
                    file = await acc.download_media(
                        msg,
                        file_name=f"{temp_dir}/",
                        progress=progress,
                        progress_args=[message, "down"]
                    )
                    break
                except Exception as dl_err:
                    if _is_flood(dl_err) and _attempt < 7 and _flood_seconds(dl_err) <= FLOOD_AUTO_WAIT_MAX:
                        await _auto_wait(smsg, message, _flood_seconds(dl_err))
                        continue
                    raise
        if not file:
            raise RuntimeError("Telegram returned no file for this message.")
       
        if os.path.exists(f'{message.id}downstatus.txt'): os.remove(f'{message.id}downstatus.txt')
    except Exception as e:
        if batch_temp.IS_BATCH.get(message.from_user.id) or "Cancelled" in str(e):
            if os.path.exists(temp_dir): shutil.rmtree(temp_dir)
            await smsg.edit("❌ **Task Cancelled**")
            return "notified"
        if _is_flood(e):
            # a long flood wait: stop the whole task ONCE with a clear message (not one error per message)
            wait_txt = fmt_wait(_flood_seconds(e))
            logger.error(f"Download flood wait ({wait_txt}) on message {msgid}: {e}")
            if os.path.exists(temp_dir): shutil.rmtree(temp_dir)
            _note(f"Telegram flood wait: try again in {wait_txt}.")
            cross_dc = "ExportAuthorization" in str(e)
            try:
                await smsg.edit(
                    "<b>⏳ Telegram Flood Wait</b>\n"
                    "━━━━━━━━━━━━━━━━━━\n"
                    f"<i>Telegram limited your account's downloads for</i> <b>{wait_txt}</b>"
                    + ("<i> (downloading from another Telegram data center).</i>" if cross_dc else ".")
                    + "\n\n<i>The task was stopped so it does not repeat the same error. "
                    "Please try again after that time. Smaller batches avoid this.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                pass
            return False
        # do not fail silently: tell the user why the download did not work
        logger.error(f"Download failed for message {msgid}: {type(e).__name__}: {e}", exc_info=True)
        _note("Download failed: " + explain_error(e, "user"))
        try:
            await smsg.edit(f"<b>❌ Download Failed</b>\n<code>{_html.escape(str(e))[:300]}</code>", parse_mode=enums.ParseMode.HTML)
        except Exception:
            pass
        return "notified"
    uploaded = False
    upload_error = None
    try:
        asyncio.create_task(upstatus(client, f'{message.id}upstatus.txt', smsg, message.chat.id))
       
        ph_path = None
        thumb_id = await db.get_thumbnail(message.from_user.id)
       
        if thumb_id:
            try:
                ph_path = await client.download_media(thumb_id, file_name=f"{temp_dir}/custom_thumb.jpg")
            except Exception as e:
                logger.error(f"Failed to download custom thumb: {e}")
        if not ph_path:
            try:
                if msg_type in THUMB_TYPES:
                    _thumb_msg = bot_src if via_bot else msg
                    _thumb_cli = client if via_bot else acc
                    _thumbs = getattr(getattr(_thumb_msg, FILE_MEDIA_ATTR[msg_type], None), "thumbs", None)
                    if _thumbs:
                        ph_path = await _thumb_cli.download_media(_thumbs[0].file_id, file_name=f"{temp_dir}/thumb.jpg")
            except:
                pass
        # no custom caption -> ORIGINAL caption only; custom caption -> original + extra caption
        custom_caption = await db.get_caption(message.from_user.id)
        final_caption = build_caption(custom_caption, original_html(msg), os.path.basename(file), humansize(file_size))
        def _cap_for(snd):
            _lim = 4096 if getattr(getattr(snd, "me", None), "is_premium", False) else 1024
            _cap, _is_html = fit_caption(final_caption, _lim)
            return _cap, (enums.ParseMode.HTML if _is_html else enums.ParseMode.DISABLED)
        async def do_send(snd, cid, **kw):
            for _a in range(4):
                try:
                    return await _do_send_once(snd, cid, **kw)
                except Exception as _e:
                    if _is_flood(_e) and _a < 3 and _flood_seconds(_e) <= 900:
                        await _auto_wait(smsg, message, _flood_seconds(_e))
                        continue
                    raise
        async def _do_send_once(snd, cid, **kw):
            cap, pm = _cap_for(snd)
            if msg_type == "Document":
                return await snd.send_document(cid, file, thumb=ph_path, caption=cap, parse_mode=pm, progress=progress, progress_args=[message, "up"], **kw)
            elif msg_type == "Video":
                return await snd.send_video(cid, file, duration=msg.video.duration, width=msg.video.width, height=msg.video.height, thumb=ph_path, caption=cap, parse_mode=pm, progress=progress, progress_args=[message, "up"], **kw)
            elif msg_type == "Audio":
                return await snd.send_audio(cid, file, thumb=ph_path, caption=cap, parse_mode=pm, progress=progress, progress_args=[message, "up"], **kw)
            elif msg_type == "Photo":
                return await snd.send_photo(cid, file, caption=cap, parse_mode=pm, **kw)
            elif msg_type == "Voice":
                return await snd.send_voice(cid, file, duration=msg.voice.duration or 0, caption=cap, parse_mode=pm, progress=progress, progress_args=[message, "up"], **kw)
            elif msg_type == "VideoNote":
                return await snd.send_video_note(cid, file, duration=msg.video_note.duration or 0, length=msg.video_note.length or 240, thumb=ph_path, progress=progress, progress_args=[message, "up"], **kw)
            elif msg_type == "Animation":
                return await snd.send_animation(cid, file, duration=msg.animation.duration or 0, width=msg.animation.width or 0, height=msg.animation.height or 0, thumb=ph_path, caption=cap, parse_mode=pm, progress=progress, progress_args=[message, "up"], **kw)
            elif msg_type == "Sticker":
                return await snd.send_sticker(cid, file, **kw)
        if dest:
            # Target chat set: bot downloads + uploads here, then forwards (As Bot / As User) and deletes its copy after 2 s
            await upload_then_forward(client, acc, message, dest_id, do_send, msg_type, actor == "user")
        else:
            # No target chat: the bot uploads into the user's chat and the message is NEVER deleted
            await do_send(client, message.chat.id)
        uploaded = True
       
    except Exception as e:
         upload_error = e
         logger.error(f"Upload failed for message {msgid} (sender: {actor}): {type(e).__name__}: {e}", exc_info=True)
         try:
             await smsg.edit(f"Upload Failed: {e}")
         except Exception:
             pass
    if os.path.exists(f'{message.id}upstatus.txt'): os.remove(f'{message.id}upstatus.txt')
    if os.path.exists(temp_dir): shutil.rmtree(temp_dir)
    await client.delete_messages(message.chat.id, [smsg.id])
    if uploaded:
        return True
    reason = explain_error(upload_error, actor)
    _note(reason)
    try:
        # the status message above is deleted, so keep the reason visible
        await client.send_message(
            message.chat.id,
            f"<b>❌ Upload Failed</b> <i>(message #{msgid})</i>\n<code>{_html.escape(reason)[:300]}</code>",
            parse_mode=enums.ParseMode.HTML
        )
    except Exception:
        pass
    if dest and dest_error_kind(upload_error, True) == "fatal":
        return False
    if _is_flood(upload_error) and _flood_seconds(upload_error) > 90:
        return False      # long flood wait: stop instead of one error per message
    return "notified"
@Client.on_callback_query()
async def button_callbacks(client: Client, callback_query: CallbackQuery):
    data = callback_query.data
    message = callback_query.message
    if not message: return
   # --- DEVELOPER INFO ---
    if data == "dev_info":
        await callback_query.answer(
            text=dev_text,
            show_alert=True
        )
    elif data == "channels_info":
        await callback_query.answer(
            text=channels_text,
            show_alert=True
        )
    elif data == "settings_btn":
        await settings_panel(client, callback_query)
    elif data == "buy_premium":
        buttons = [
            [InlineKeyboardButton("📸 Send Payment Proof", url=OWNER_LINK)],
            [InlineKeyboardButton("⬅️ Back to Home", callback_data="start_btn")]
        ]
        await client.edit_message_media(
            chat_id=message.chat.id,
            message_id=message.id,
            media=InputMediaPhoto(
                media=SUBSCRIPTION,
                caption=script.PREMIUM_TEXT
            ),
            reply_markup=InlineKeyboardMarkup(buttons)
        )
    elif data == "help_btn":
        buttons = [[InlineKeyboardButton("⬅️ Back to Home", callback_data="start_btn")]]
        await client.edit_message_caption(
            chat_id=message.chat.id,
            message_id=message.id,
            caption=script.HELP_TXT,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode=enums.ParseMode.HTML
        )
  
    elif data == "about_btn":
        buttons = [[InlineKeyboardButton("⬅️ Back to Home", callback_data="start_btn")]]
        await client.edit_message_caption(
            chat_id=message.chat.id,
            message_id=message.id,
            caption=script.ABOUT_TXT,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode=enums.ParseMode.HTML
        )
    elif data == "start_btn":
        bot = await client.get_me()
        apis = ["https://api.waifu.pics/sfw/waifu", "https://nekos.life/api/v2/img/waifu"]
        api_url = random.choice(apis)
        try:
            response = requests.get(api_url)
            response.raise_for_status()
            photo_url = response.json()["url"]
        except Exception as e:
            logger.error(f"Failed to fetch image from API: {e}")
            photo_url = "https://graph.org/file/e2da63735f5a0c0110538-2001962c850d6624c4.jpg"
        buttons = [
            [
                InlineKeyboardButton("💎 Buy Premium", callback_data="buy_premium"),
                InlineKeyboardButton("🆘 Help & Guide", callback_data="help_btn")
            ],
            [
                InlineKeyboardButton("⚙️ Settings Panel", callback_data="settings_btn"),
                InlineKeyboardButton("ℹ️ About Bot", callback_data="about_btn")
            ],
            [
                InlineKeyboardButton(f'📢 {CHANNEL_NAME}', url=CHANNEL_LINK),
                InlineKeyboardButton('👨‍💻 Developers', url=OWNER_LINK)
            ]
        ]
        await client.edit_message_media(
            chat_id=message.chat.id,
            message_id=message.id,
            media=InputMediaPhoto(
                media=photo_url,
                caption=script.START_TXT.format(callback_query.from_user.mention, bot.username, bot.first_name)
            ),
            reply_markup=InlineKeyboardMarkup(buttons)
        )
    elif data == "close_btn":
        await message.delete()
    elif data in ["cmd_list_btn", "user_stats_btn", "dump_chat_btn", "thumb_btn", "caption_btn"]:
        pass
    await callback_query.answer()
