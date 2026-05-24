from __future__ import annotations

import random

import nextcord

from bot_app import GUILD_ID, bot


@bot.slash_command(
    name="randomteams",
    description="Teilt alle User aus deinem aktuellen Voice-Channel zufaellig in 2 Teams auf und moved sie.",
    guild_ids=[GUILD_ID],
)
async def random_teams(interaction: nextcord.Interaction):
    team_1_channel_id = 1506380348596949043
    team_2_channel_id = 1506380369501618216

    if interaction.user.voice is None or interaction.user.voice.channel is None:
        await interaction.response.send_message(
            "Du musst in einem Voice-Channel sein, um den Command zu benutzen.",
            ephemeral=True,
        )
        return

    source_channel = interaction.user.voice.channel
    members = [member for member in source_channel.members if not member.bot]

    if len(members) < 2:
        await interaction.response.send_message(
            "Es muessen mindestens 2 nicht-Bot User im Voice-Channel sein.",
            ephemeral=True,
        )
        return

    team_1_channel = interaction.guild.get_channel(team_1_channel_id)
    team_2_channel = interaction.guild.get_channel(team_2_channel_id)

    if not isinstance(team_1_channel, nextcord.VoiceChannel) or not isinstance(team_2_channel, nextcord.VoiceChannel):
        await interaction.response.send_message(
            "Mindestens einer der Ziel-Channels ist kein gueltiger Voice-Channel.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=False)

    random.shuffle(members)
    split_index = (len(members) + 1) // 2
    team_1 = members[:split_index]
    team_2 = members[split_index:]

    moved_count = 0
    failed_moves: list[str] = []

    for member in team_1:
        try:
            await member.move_to(team_1_channel)
            moved_count += 1
        except nextcord.Forbidden:
            failed_moves.append(member.display_name)

    for member in team_2:
        try:
            await member.move_to(team_2_channel)
            moved_count += 1
        except nextcord.Forbidden:
            failed_moves.append(member.display_name)

    def _truncate_field(value: str, max_len: int = 1024) -> str:
        if len(value) <= max_len:
            return value
        return value[: max_len - 3] + "..."

    embed = nextcord.Embed(
        title="Random Teams wurden erstellt",
        description="Folgende User wurden in 2 Teams aufgeteilt und verschoben:",
        color=nextcord.Color.blurple(),
    )
    embed.add_field(
        name=f"Team 1 -> {team_1_channel.mention}",
        value=_truncate_field(", ".join(member.display_name for member in team_1) or "-"),
        inline=False,
    )
    embed.add_field(
        name=f"Team 2 -> {team_2_channel.mention}",
        value=_truncate_field(", ".join(member.display_name for member in team_2) or "-"),
        inline=False,
    )

    if failed_moves:
        embed.add_field(
            name="Nicht verschoben",
            value=_truncate_field(", ".join(failed_moves)),
            inline=False,
        )

    embed.set_footer(text=f"Ausgelost von {interaction.user.display_name}")
    await interaction.followup.send(embed=embed)
