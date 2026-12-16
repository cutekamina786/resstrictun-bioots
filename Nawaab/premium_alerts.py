# Premium subscription alerts (sent by the bot into the user's DM)
#   * subscription given   -> details (since when, until when, time left, name, @username, id)
#   * subscription removed -> "removed" message + Contact the Owner button
#   * 24 hours before it ends -> automatic "expiring" alert + Contact the Owner button
import asyncio
from datetime import datetime, timedelta
from pyrogram import enums
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database.db import db
from logger import LOGGER
from premium_emoji import url_btn
from premium_ui import buy_button

logger = LOGGER(__name__)

CONTACT_URL = "https://t.me/SmartBoy_ApnaMS"
CHECK_EVERY = 300            # the watcher looks at every subscription every 5 minutes
ALERT_BEFORE = timedelta(hours=24)

# (flag stored in the user's document, kind, expiry field)
_KINDS = (
    ("prem_alert_for", "premium", "premium_expiry"),
    ("auth_alert_for", "auth", "auth_expiry"),
)


def _helpers():
    # imported lazily: premium.py imports this module
    from Nawaab.premium import _to_ist, _fmt_ist, _fmt_left
    return _to_ist, _fmt_ist, _fmt_left


def _owner_button():
    # renew / buy again: payment bot button + contact the owner
    return InlineKeyboardMarkup([
        [buy_button()],
        [url_btn("🗿 Contact the Owner", CONTACT_URL, "primary")],
    ])


async def _profile(client, user_id):
    """(display name, '@username' or 'Not available')"""
    try:
        u = await client.get_users(user_id)
        name = " ".join(x for x in (u.first_name, u.last_name) if x) or str(user_id)
        uname = f"@{u.username}" if u.username else "Not available"
        return name, uname
    except Exception:
        return str(user_id), "Not available"


def _esc(x):
    import html
    return html.escape(str(x))


async def notify_granted(client, user_id):
    """DM the user the details of the subscription the owner just gave. Returns True if the DM was delivered."""
    _to_ist, _fmt_ist, _fmt_left = _helpers()
    user = await db.col.find_one({'id': int(user_id)}) or {}
    if user.get("is_premium"):
        start_raw, end_raw = user.get("premium_start"), user.get("premium_expiry")
    elif user.get("is_auth"):
        start_raw, end_raw = user.get("auth_start"), user.get("auth_expiry")
    else:
        return False
    now = datetime.now().astimezone()
    start = _to_ist(start_raw) or _to_ist(now)
    end = _to_ist(end_raw)
    name, uname = await _profile(client, user_id)
    if end is None:
        until, left = "Lifetime (Permanent)", "Never expires ♾️"
    else:
        until, left = _fmt_ist(end), _fmt_left(end - _to_ist(now))
    text = (
        "<b>🎉 Premium Subscription Activated!</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"<b>👤 Name:</b> {_esc(name)}\n"
        f"<b>🔖 Username:</b> {_esc(uname)}\n"
        f"<b>🆔 User ID:</b> <code>{user_id}</code>\n\n"
        f"<b>🟢 Activated On:</b> <code>{_fmt_ist(start)}</code>\n"
        f"<b>📅 Valid Till:</b> <code>{until}</code>\n"
        f"<b>⌛ Time Remaining:</b> <code>{left}</code>\n\n"
        "<i>Enjoy unlimited saves, 4GB+ files and the /batch bulk downloader. Thank you for supporting us 💎</i>"
    )
    try:
        await client.send_message(int(user_id), text, parse_mode=enums.ParseMode.HTML)
        return True
    except Exception as e:
        logger.warning(f"Could not DM premium-granted alert to {user_id}: {e}")
        return False


async def notify_removed(client, user_id):
    """DM the user that the subscription was removed. Returns True if the DM was delivered."""
    text = (
        "<b>Your Subscription is Removed ⚠️</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "<i>Your premium subscription has been removed by the owner.</i>\n\n"
        "<b>If you think this was a mistake, please contact the owner.</b>"
    )
    try:
        await client.send_message(int(user_id), text, reply_markup=_owner_button(), parse_mode=enums.ParseMode.HTML)
        return True
    except Exception as e:
        logger.warning(f"Could not DM premium-removed alert to {user_id}: {e}")
        return False


async def _send_expiring(client, user_id, end, left_td):
    _to_ist, _fmt_ist, _fmt_left = _helpers()
    secs = max(0, int(left_td.total_seconds()))
    hours, rem = divmod(secs, 3600)
    left_txt = f"{hours}h {rem // 60}m"
    text = (
        "<b>Your Subscription is Expiring Soon ⏰</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"<b>Your subscription is expiring in 1 day</b> <i>(only {left_txt} left)</i>.\n"
        f"<b>📅 Ends On:</b> <code>{_fmt_ist(end)}</code>\n\n"
        "<b>Renew it from the Owner</b> to keep your premium access without a break."
    )
    await client.send_message(int(user_id), text, reply_markup=_owner_button(), parse_mode=enums.ParseMode.HTML)


async def check_once(client):
    """One pass over every active subscription."""
    _to_ist, _fmt_ist, _fmt_left = _helpers()
    now = _to_ist(datetime.now().astimezone())
    cursor = db.col.find({"$or": [{"is_premium": True}, {"is_auth": True}]})
    async for user in cursor:
        uid = user.get("id")
        if uid is None:
            continue
        for flag, kind, expiry_field in _KINDS:
            active_field = "is_premium" if kind == "premium" else "is_auth"
            raw = user.get(expiry_field)
            if not user.get(active_field) or raw in (None, ""):
                continue                                   # off, or permanent
            end = _to_ist(raw)
            if end is None:
                continue
            left = end - now
            if left <= timedelta(0):
                # expired: switch it off so the database stays correct (no message is sent)
                try:
                    if kind == "premium":
                        await db.check_premium(uid)
                    else:
                        await db.check_auth(uid)
                except Exception:
                    pass
                continue
            marker = str(raw)
            if left <= ALERT_BEFORE and user.get(flag) != marker:
                try:
                    await _send_expiring(client, uid, end, left)
                except Exception as e:
                    logger.warning(f"Could not DM expiring alert to {uid}: {e}")
                # remember it even when the DM failed (user blocked the bot): no retry spam every 5 minutes
                await db.set_alert_flag(uid, flag, marker)
                await asyncio.sleep(0.5)


async def _watch(client):
    await asyncio.sleep(20)
    while True:
        try:
            await check_once(client)
        except Exception as e:
            logger.error(f"Premium expiry watcher error: {type(e).__name__}: {e}")
        await asyncio.sleep(CHECK_EVERY)


_started = False


def start_background(client):
    """Called once from bot.py after the bot has logged in."""
    global _started
    if _started:
        return
    _started = True
    asyncio.create_task(_watch(client))
    logger.info(f"[PremiumAlerts] watcher started (checks every {CHECK_EVERY}s, alert {ALERT_BEFORE} before expiry)")
