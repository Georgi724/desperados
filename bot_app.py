import os
import nextcord
from nextcord.ext import commands

# Load sensitive/config values from environment variables instead of hardcoding them.
TOKEN = os.environ.get("DESPERADOS_TOKEN")
if not TOKEN:
	raise RuntimeError(
		"Environment variable DESPERADOS_TOKEN is not set. Set it to your bot token."
	)

# Optional: set GUILD_ID via env or fall back to the existing default value
GUILD_ID = int(os.environ.get("DESPERADOS_GUILD_ID", "1506378242192441376"))

intents = nextcord.Intents.default()
intents.message_content = True
intents.members = True
intents.voice_states = True

bot = commands.Bot(intents=intents)
