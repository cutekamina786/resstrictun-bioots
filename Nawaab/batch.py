# /batch - Premium bulk downloader (replaces the old "range link" system: https://t.me/c/123/10-20 is closed)
#
# Flow:  /batch  ->  starting link  ->  how many (1-100)  ->  download with 1/100, 2/100 ... progress
#        -> the next link is calculated automatically (start + count) and the next batch starts by itself after 11 s
import asyncio
from pyrogram import Client, filters, enums
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
from premium_ui import buy_button
from database.db import db
from Nawaab.start import (
    BATCH_STATE, CANCEL_HINT, ensure_free, parse_telegram_link, link_has_range, link_base,
    get_account, process_links
)
from logger import LOGGER

logger = LOGGER(__name__)

BATCH_MAX = 100


@Client.on_message(filters.command(["batch"]) & filters.private)
async def batch_cmd(client: Client, message: Message):
    uid = message.from_user.id
    if not await db.is_user_exist(uid):
        await db.add_user(uid, message.from_user.first_name)

    # ---- Free users: paid command ----
    if not await db.has_unlimited_access(uid):
        BATCH_STATE.pop(uid, None)
        return await message.reply_text(
            "<b>🔒 Batch Mode is Premium Only</b>\n\n"
            "<b>You are a Free user.</b> This command is <b>Paid</b>, so please upgrade your plan to use bulk downloading 💎",
            reply_markup=InlineKeyboardMarkup([[buy_button()]]),
            parse_mode=enums.ParseMode.HTML
        )

    # a running task, a pending auto-continue or a task that is still stopping after /cancel:
    # the user is told to /cancel first (this command never cancels anything by itself)
    why = await ensure_free(uid)
    if why:
        BATCH_STATE.pop(uid, None)
        return await message.reply_text(why, parse_mode=enums.ParseMode.HTML)

    BATCH_STATE[uid] = {"step": "link"}
    await message.reply_text(
        "<b>Batch Mode is now Activated ✅</b>\n\n"
        "Send the <b>starting link</b> from where you want to download. " + CANCEL_HINT + "\n\n"
        "<i>Public or private channel / group links both work, e.g.</i>\n"
        "<code>https://t.me/TeamNawaab/65</code>\n"
        "<code>https://t.me/c/3639501554/2025</code>",
        parse_mode=enums.ParseMode.HTML,
        reply_markup=ReplyKeyboardRemove()
    )


async def handle_batch_input(client: Client, message: Message):
    """Called from start.save() while the user is inside /batch (text = starting link, or the number)."""
    uid = message.from_user.id
    st = BATCH_STATE.get(uid)
    if st is None:
        return
    text = (message.text or "").strip()

    # premium may have ended while the user was typing
    if not await db.has_unlimited_access(uid):
        BATCH_STATE.pop(uid, None)
        return await message.reply_text(
            "<b>🔒 Batch Mode is Premium Only</b>\n\n<b>Your premium is not active.</b> Upgrade to use /batch.",
            reply_markup=InlineKeyboardMarkup([[buy_button()]]),
            parse_mode=enums.ParseMode.HTML
        )

    kind, target, from_id, _ = parse_telegram_link(text) if "t.me/" in text else (None, None, None, None)

    # ================= step 1 : starting link (a link at step 2 simply replaces it) =================
    if st["step"] == "link" or kind is not None:
        if kind is None:
            return await message.reply_text(
                "<b>⚠️ Link Not Recognized</b>\n\n"
                "<i>Send the starting link of the post, e.g.</i> <code>https://t.me/TeamNawaab/65</code>\n"
                "<i>or send /cancel to abort.</i>",
                parse_mode=enums.ParseMode.HTML
            )
        if link_has_range(text):
            return await message.reply_text(
                "<b>⚠️ Send ONE post link</b> <i>(the starting post)</i>, not a range like 10-20.\n"
                "<i>You choose the amount in the next step.</i>",
                parse_mode=enums.ParseMode.HTML
            )
        if kind != "public":
            # private channel / group: the user must be logged in and a member there
            session = await db.get_session(uid)
            if session is None:
                BATCH_STATE.pop(uid, None)
                return await message.reply_text(
                    "<b>🔒 Login Required</b>\n\n"
                    "<i>This is a private chat, so first login with /login, then send /batch again.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
            try:
                acc = await get_account(uid, session)
            except Exception as e:
                BATCH_STATE.pop(uid, None)
                return await message.reply_text(
                    "<b>❌ Authentication Failed</b>\n\n"
                    "<i>Your session may have expired. Please /logout and /login again, then send /batch.</i>\n"
                    f"<code>{e}</code>",
                    parse_mode=enums.ParseMode.HTML
                )
            ok = True
            try:
                await asyncio.wait_for(acc.get_messages(target, from_id), 45)
            except Exception:
                try:
                    await asyncio.wait_for(acc.get_chat(target), 45)
                    await asyncio.wait_for(acc.get_messages(target, from_id), 45)
                except Exception:
                    ok = False
            if not ok:
                BATCH_STATE.pop(uid, None)
                return await message.reply_text(
                    "<b>❌ Cannot Access This Chat</b>\n\n"
                    "<i>Your logged-in account is not a member of this private channel/group (or the link is wrong). "
                    "Join it with your account, then send /batch again.</i>",
                    parse_mode=enums.ParseMode.HTML
                )
        BATCH_STATE[uid] = {
            "step": "count", "kind": kind, "target": target,
            "from_id": from_id, "base": link_base(text), "link": text
        }
        return await message.reply_text(
            "<b>✅ Starting Link Saved</b>\n\n"
            f"<b>How many contents do you want to extract in one time?</b>\n"
            f"Send a number between <b>1</b> and <b>{BATCH_MAX}</b>.\n\n"
            f"<i>Batch mode is Premium: up to {BATCH_MAX} contents at one time because of Telegram limitations. "
            f"After {BATCH_MAX} downloads send /batch again, then the starting link after your last post "
            "(I will show you the exact link).</i>\n\n"
            f"<b>🔄 Auto-Continue:</b> <i>when this batch is finished, the next batch (same number) starts automatically "
            "after 11 seconds from the next link. Other messages do not stop it, only /cancel does.</i>\n\n"
            f"<i>{CANCEL_HINT}</i>",
            parse_mode=enums.ParseMode.HTML
        )

    # ================= step 2 : how many =================
    if not text.isdigit():
        return await message.reply_text(
            f"<b>⚠️ Invalid Input</b>\n\n<i>Please send only a number between 1 and {BATCH_MAX}, or /cancel to abort.</i>",
            parse_mode=enums.ParseMode.HTML
        )
    n = int(text)
    if n < 1 or n > BATCH_MAX:
        why = "below the minimum" if n < 1 else f"above the limit of {BATCH_MAX}"
        return await message.reply_text(
            f"<b>❌ Invalid Number:</b> <code>{n}</code> is {why}.\n\n"
            f"<i>You can extract <b>1 to {BATCH_MAX}</b> contents at one time (Telegram limitations). "
            "Send a number in that range again, or /cancel to abort.</i>",
            parse_mode=enums.ParseMode.HTML
        )
    why = await ensure_free(uid)
    if why:
        BATCH_STATE.pop(uid, None)
        return await message.reply_text(why, parse_mode=enums.ParseMode.HTML)

    BATCH_STATE.pop(uid, None)
    from_id = st["from_id"]
    to_id = from_id + n - 1
    await message.reply_text(
        f"<b>🚀 Starting {n} content(s)</b>\n"
        f"<i>From post</i> <code>{from_id}</code> <i>to</i> <code>{to_id}</code>.\n"
        f"<i>{CANCEL_HINT}</i>",
        parse_mode=enums.ParseMode.HTML
    )
    # the task runs in the background (this handler returns at once); its progress has its own message
    await process_links(client, message, st["kind"], st["target"], from_id, to_id, batch_mode=True, base=st["base"])
