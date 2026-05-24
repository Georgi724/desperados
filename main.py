from bot_app import TOKEN, bot

import features.lobby  # noqa: F401
import features.randomteams  # noqa: F401


@bot.event
async def on_ready():
    print(f"Bot ready: {bot.user} (guild {bot.guilds[0].id if bot.guilds else 'n/a'})")


if __name__ == "__main__":
    bot.run(TOKEN)
