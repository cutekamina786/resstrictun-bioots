"""
Premium screen (text + buttons) shared by every place that shows the premium plans:
/start -> Buy Premium, /plan /myplan /premium, "Upgrade to Premium", /batch lock ...

One place to edit - change the text here and it changes everywhere.
"""

from pyrogram.types import InlineKeyboardMarkup

from config import BUY_PREMIUM_URL, BUSINESS_ID_URL, PREMIUM_BOT_USERNAME
from premium_emoji import btn, url_btn

BUY_LABEL = "Buy Premium Subscription 🗿"
CONTACT_LABEL = "💼 Contact BusinessID"

PREMIUM_TEXT = f"""<b>💎 Premium Membership Plans</b>
<b>Unlock Unlimited Access & Advanced Features!</b>
<blockquote><b>✨ Key Benefits:</b>
<b>♾️ Unlimited Daily Downloads</b>
<b>📂 Support for 4GB+ File Sizes</b>
<b>⚡ Instant Processing (Zero Delay)</b>
<b>🖼 Customizable Thumbnails</b>
<b>📝 Personalized Captions</b>
<b>🛂 24/7 Priority Support</b></blockquote>
<blockquote><b>Pricing Options 💳</b></blockquote>
• <b>1 Week:</b> ₹50 / $0.5
• <b>1 Month:</b> ₹150 / $1.5
• <b>3 Month:</b> ₹300 / $3
<blockquote><b>Secure Payment 👇</b></blockquote>
<b>Tap on "Buy Premium Subscription" and you will be redirected to our payment bot @{PREMIUM_BOT_USERNAME} — the Save Restriction Bot is auto selected there. Now choose your plan, make the payment and send the screenshot, and your premium subscription will be activated automatically & instantly.</b>
"""


def premium_markup(second_text: str = "⬅️ Back to Home", second_data: str = "start_btn") -> InlineKeyboardMarkup:
    """
    The 3 buttons of the premium screen:
      1. Buy Premium Subscription 🗿  -> opens the payment bot (Save Restriction Bot cart)
      2. Back (Back to Home / Close Menu ...)  - the same button as before
      3. Contact BusinessID
    """
    return InlineKeyboardMarkup([
        [url_btn(BUY_LABEL, BUY_PREMIUM_URL, "success")],
        [btn(second_text, second_data, style="danger")],
        [url_btn(CONTACT_LABEL, BUSINESS_ID_URL, "primary")],
    ])


def buy_button():
    """A single green 'Buy Premium Subscription' URL button (for lock / limit messages)."""
    return url_btn(BUY_LABEL, BUY_PREMIUM_URL, "success")
