from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

import nextcord
from nextcord import SlashOption

from bot_app import GUILD_ID, bot

active_lobbies: dict[str, "LobbyView"] = {}


class LobbyView(nextcord.ui.View):
    def __init__(self, organizer: nextcord.Member, slots: int, scheduled_at: str):
        super().__init__(timeout=None)
        self.organizer = organizer
        self.slots = max(1, int(slots))
        self.scheduled_at = scheduled_at
        self.participants: list[nextcord.Member] = [organizer]
        self.message: nextcord.Message | None = None
        self.voice_channel: nextcord.VoiceChannel | None = None

    def build_embed(self) -> nextcord.Embed:
        participant_names = ", ".join(member.display_name for member in self.participants) or "(keine)"
        embed = nextcord.Embed(
            title=f"Lobby: {self.scheduled_at}",
            description=f"Organizer: {self.organizer.mention}",
            color=nextcord.Color.green(),
        )
        embed.add_field(name=f"Slots: {len(self.participants)}/{self.slots}", value=participant_names, inline=False)
        embed.set_footer(text="Druecke Anmelden, um teilzunehmen.")
        return embed

    async def update_message(self):
        if self.message:
            await self.message.edit(embed=self.build_embed(), view=self)

    @nextcord.ui.button(label="Anmelden", style=nextcord.ButtonStyle.green)
    async def join_button(self, button: nextcord.ui.Button, interaction: nextcord.Interaction):
        user = interaction.user
        if user.bot:
            await interaction.response.send_message("Bots koennen sich nicht anmelden.", ephemeral=True)
            return
        if user in self.participants:
            await interaction.response.send_message("Du bist bereits angemeldet.", ephemeral=True)
            return
        if len(self.participants) >= self.slots:
            await interaction.response.send_message("Alle Slots sind bereits voll.", ephemeral=True)
            return

        self.participants.append(user)
        await interaction.response.send_message(
            f"{user.display_name} angemeldet ({len(self.participants)}/{self.slots}).",
            ephemeral=True,
        )

        if len(self.participants) >= self.slots:
            for child in self.children:
                child.disabled = True
            await self.update_message()
            if self.message:
                await self.message.channel.send(
                    f"Lobby voll: Teilnehmer: {', '.join(member.mention for member in self.participants)}"
                )
            if self.message and str(self.message.id) in active_lobbies:
                del active_lobbies[str(self.message.id)]
            return

        await self.update_message()


def _parse_time(value: str) -> float | None:
    now = datetime.now()
    for fmt in ("%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            parsed = datetime.strptime(value, fmt)
            if fmt == "%H:%M":
                parsed = parsed.replace(year=now.year, month=now.month, day=now.day)
                if parsed < now:
                    parsed += timedelta(days=1)
            return max(0.0, (parsed - now).total_seconds())
        except ValueError:
            continue
    return None


async def _create_lobby(interaction: nextcord.Interaction, time_value: str, slots: int, mode: str):
    await interaction.response.defer(ephemeral=False)

    delay = _parse_time(time_value)
    if delay is None:
        await interaction.followup.send(
            "Zeit konnte nicht geparst werden. Nutze HH:MM oder YYYY-MM-DD HH:MM.",
            ephemeral=True,
        )
        return

    view = LobbyView(interaction.user, slots, f"{mode} @ {time_value}")
    embed = view.build_embed()
    embed.title = f"Lobby: {mode}"

    voice_channel = None
    if isinstance(interaction.user, nextcord.Member) and interaction.user.voice and interaction.user.voice.channel:
        voice_channel = interaction.user.voice.channel

    description = f"Geplant fuer: {time_value}\nOrganizer: {interaction.user.mention}"
    if voice_channel:
        description += f"\nVoice: {voice_channel.mention}"
    embed.description = description
    view.voice_channel = voice_channel

    await interaction.followup.send(
        content="@everyone",
        embed=embed,
        view=view,
        allowed_mentions=nextcord.AllowedMentions(everyone=True),
    )
    message = await interaction.original_message()
    view.message = message
    active_lobbies[str(message.id)] = view

    async def _reminder():
        await asyncio.sleep(delay)
        if str(message.id) not in active_lobbies:
            return

        not_joined = [member.mention for member in view.participants if not (member.voice and member.voice.channel)]
        if not_joined:
            mentions = ", ".join(not_joined)
            await message.channel.send(
                f"Erinnerung: Lobby {mode} startet jetzt. Noch nicht in einem Voice-Channel: {mentions}",
                allowed_mentions=nextcord.AllowedMentions(users=True),
            )
        else:
            await message.channel.send(
                f"Erinnerung: Lobby {mode} startet jetzt. Alle angemeldeten Teilnehmer sind in einem Voice-Channel."
            )

        for child in view.children:
            child.disabled = True
        await view.update_message()
        active_lobbies.pop(str(message.id), None)

    bot.loop.create_task(_reminder())


@bot.slash_command(
    name="lobby_erstellen",
    description="Erstelle eine Lobby: /lobby_erstellen <time> (Modus: 5q Ranked, Slots: 5)",
    guild_ids=[GUILD_ID],
)
async def lobby_erstellen(
    interaction: nextcord.Interaction,
    time: str = SlashOption(description="Uhrzeit HH:MM"),
):
    await _create_lobby(interaction, time, 5, "5q Ranked")


@bot.slash_command(
    name="lobby_custom",
    description="Erstelle eine Custom Lobby: /lobby_custom <time> <slots=10>",
    guild_ids=[GUILD_ID],
)
async def lobby_custom(
    interaction: nextcord.Interaction,
    time: str = SlashOption(description="Uhrzeit HH:MM oder YYYY-MM-DD HH:MM"),
    slots: int = SlashOption(description="Anzahl Spieler (default 10)", required=False, default=10),
):
    await _create_lobby(interaction, time, slots, "Custom Game")
