import discord
from discord.ext import commands, tasks
from discord import app_commands
import os
from dotenv import load_dotenv
from datetime import datetime
import asyncio

load_dotenv()
TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

EMOJIS = ["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣"]
MAX_PER_TEAM = 5

stored_message_id = None
stored_channel_id = None


# ✅ Bot prêt
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Connecté en tant que {bot.user}")


# 🚀 Slash command /teams
@bot.tree.command(name="teams", description="Créer un vote pour les équipes")
async def teams(interaction: discord.Interaction):

    global stored_message_id, stored_channel_id

    msg = await interaction.channel.send(
        "@everyone Réagissez avec un chiffre pour choisir votre équipe (max 5 par équipe)"
    )

    # Ajouter les réactions
    for emoji in EMOJIS:
        await msg.add_reaction(emoji)

    stored_message_id = msg.id
    stored_channel_id = interaction.channel.id

    await interaction.response.send_message("✅ Vote lancé !", ephemeral=True)


# 🎯 Gestion des réactions
@bot.event
async def on_reaction_add(reaction, user):
    if user.bot:
        return

    if stored_message_id is None:
        return

    if reaction.message.id != stored_message_id:
        return

    message = reaction.message

    # Petite pause pour sync Discord
    await asyncio.sleep(0.3)

    # 🔁 1 seule équipe par joueur
    for react in message.reactions:
        if react.emoji != reaction.emoji:
            users = await react.users().flatten()
            if user in users:
                await react.remove(user)

    # ⛔ Limite 5 joueurs
    users = await reaction.users().flatten()
    users = [u for u in users if not u.bot]

    if len(users) > MAX_PER_TEAM:
        await reaction.remove(user)


# ⏰ Générer les équipes
async def generate_teams():
    if stored_channel_id is None:
        return

    channel = bot.get_channel(stored_channel_id)
    message = await channel.fetch_message(stored_message_id)

    teams = {}

    for reaction in message.reactions:
        users = await reaction.users().flatten()
        users = [u for u in users if not u.bot]

        if users:
            teams[reaction.emoji] = users

    if not teams:
        await channel.send("❌ Aucun joueur.")
        return

    result = "**📊 Équipes :**\n"

    for emoji, users in teams.items():
        mentions = [u.mention for u in users]
        result += f"\n{emoji} → {', '.join(mentions)}"

    await channel.send(result)


# ⏱️ Vérifie toutes les minutes
@tasks.loop(minutes=1)
async def check_time():
    now = datetime.now()

    if now.hour == 20 and now.minute == 0:
        await generate_teams()


@check_time.before_loop
async def before_loop():
    await bot.wait_until_ready()


check_time.start()

bot.run(TOKEN)
