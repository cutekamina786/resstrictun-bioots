"""
Save Restricted Content Bot Configuration

Developed by: Vip Nawaab
Telegram: Team Nawaab

Please retain this credit if you use or modify this project.
"""

import os


# ==============================
# Telegram Bot Credentials
# ==============================

BOT_TOKEN = os.environ.get("BOT_TOKEN", "") #enter Your Bot Token
API_ID = int(os.environ.get("API_ID", "38498066")) #Enter Your Api ID
API_HASH = os.environ.get("API_HASH", "c9696114751feacdeb1b4487f5839a1a") #Enter Your Api Hash


# ==============================
# Owner Configuration
# ==============================

# set your own Telegram user ID in the OWNER_ID environment variable.
OWNER_ID = int(os.environ.get("OWNER_ID", "8909902924")) #Enter Your Owner ID


# ==============================
# Branding (change ONLY here - every text, button and link of the bot reads these)
# ==============================

# Owner / contact / developer username shown everywhere (contact, developer, help,
# premium, payment, "Developed by" ...). Keep the leading "@".
OWNER_USERNAME = os.environ.get("OWNER_USERNAME", "@SmartBoy_ApnaMS")
if not OWNER_USERNAME.startswith("@"):
    OWNER_USERNAME = "@" + OWNER_USERNAME
# Link built automatically from the username above (https://t.me/<username>)
OWNER_LINK = f"https://t.me/{OWNER_USERNAME[1:]}"

# ------------------------------------------------------------------
# Premium purchase (Nawaab Premium Bot = the separate payment bot)
# ------------------------------------------------------------------
# Username of THIS bot (shown in the payment bot) - without "@"
BOT_PUBLIC_USERNAME = os.environ.get("BOT_PUBLIC_USERNAME", "Nawaab_SaveRestrictionBot").lstrip("@")
# The payment bot where users buy the premium subscription - without "@"
PREMIUM_BOT_USERNAME = os.environ.get("PREMIUM_BOT_USERNAME", "Nawaab_PremiumBot").lstrip("@")
# Start parameter: opens the Save Restriction Bot cart (plans) directly in the payment bot
PREMIUM_BOT_START = os.environ.get("PREMIUM_BOT_START", "nawaab")
# "Buy Premium Subscription" button link  ->  https://t.me/Nawaab_PremiumBot?start=nawaab
BUY_PREMIUM_URL = f"https://t.me/{PREMIUM_BOT_USERNAME}?start={PREMIUM_BOT_START}"
# "Contact BusinessID" button link
BUSINESS_ID_URL = os.environ.get("BUSINESS_ID_URL", "https://t.me/Nawaab_BusinessID")


# Channel name shown everywhere (buttons, captions, texts) and the channel link it opens.
CHANNEL_NAME = os.environ.get("CHANNEL_NAME", "Team Nawaab")
CHANNEL_LINK = os.environ.get("CHANNEL_LINK", "https://t.me/TeamNawaab")


# ==============================
# Database Configuration
# ==============================

DB_URI = os.environ.get("DB_URI", "mongodb+srv://powerofsensei618_db_user:LuRAYxYPsif5ndvK@cluster0.rizt0nu.mongodb.net/?appName=Cluster0")
DB_NAME = os.environ.get("DB_NAME", "SaveRestricted2")


# ==============================
# Logging Configuration
# ==============================

# Replace with your Telegram log channel ID (example: -1001234567890)
LOG_CHANNEL = int(os.environ.get("LOG_CHANNEL", "-1004441195247")) #Only Get New Users Notifications.


# ==============================
# Force Subscribe
# ==============================

# True  = every user must first join ALL the channels below to use the bot.
# False = force subscribe is off (the bot works as before).
FORCE_SUB_ENABLED = os.environ.get("FORCE_SUB_ENABLED", "True").lower() == "true"

# True = the owner is exempt (the owner does not have to join).
FORCE_SUB_EXEMPT_OWNER = os.environ.get("FORCE_SUB_EXEMPT_OWNER", "True").lower() == "true"

# How often (in seconds) the bot re-checks saved members to catch users who left a channel
# (backup for the instant leave detection). 0 = off.
FORCE_SUB_SWEEP_SECONDS = int(os.environ.get("FORCE_SUB_SWEEP_SECONDS", "60"))

# The channels. Every channel has 3 fields:
#   title   -> name shown on the button / in messages
#   link    -> channel link (fallback; the bot also creates personal invite links itself)
#   chat_id -> the channel's chat id (the "-100..." one). The bot must be ADMIN in that channel.
# NOTE: a channel whose chat_id is still the "-100XXXXXXXXXX" placeholder is ignored.
FORCE_SUB_CHANNELS = [
    {"title": f"📢 {CHANNEL_NAME}", "link": CHANNEL_LINK, "chat_id": "-1003330631655"},
    {"title": "✌️Team Cinderella", "link": "https://t.me/TeamCinderella", "chat_id": "-1003855447385"},
]


# ==============================
# Error Handling
# ==============================

# Set to True to send error messages to users
ERROR_MESSAGE = os.environ.get("ERROR_MESSAGE", "True").lower() == "true"
