import os
import json
import random
import asyncio
import io

import discord
from discord.ext import commands
from discord import app_commands


# =========================
# CONFIGURATION
# =========================
# ⚠️ Mets ici ton NOUVEAU token (régénéré sur le portail développeur Discord).
# Ne le partage JAMAIS, même par erreur dans un message ou une capture.
bot.run(os.getenv("TOKEN"))

FICHIER_STOCK = "messages.json"
FICHIER_CONFIG = "config.json"
FICHIER_NOTIME = "notime.json"

OWNER_ID = 1519688764216184982          # Ton ID Discord
SERVEUR_AUTORISE = 1525232591182106694  # ID de ton serveur

ROLE_AUTORISE = "👑"  # Nom du rôle qui a les mêmes droits que toi sur certaines commandes
ROLE_MEMBRE_DE_BASE = "👤 • Membre"  # Rôle conservé par +deleterole

NOMS_FICHIERS = [
    "shadow rp",
    "hyox rp",
    "mayork rp",
    "work rp",
    "work rp v2",
    "military rp",
    "jugement wars rp",
    "argeles rp",
    "islow rp",
    "jugement 4k",
]

DOSSIER_FICHIERS = os.path.join(os.path.dirname(__file__), "fichiers_data")
CONFIG_FICHIERS_PATH = os.path.join(os.path.dirname(__file__), "fichiers_config.json")

os.makedirs(DOSSIER_FICHIERS, exist_ok=True)


# =========================
# BOT (un seul objet, tout s'accroche dessus)
# =========================
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="+", intents=intents)


def is_owner():
    async def predicate(ctx):
        return ctx.author.id == OWNER_ID
    return commands.check(predicate)


def a_le_role_autorise(member: discord.Member) -> bool:
    """Vérifie si le membre possède le rôle 👑 (ou est le owner)."""
    if member.id == OWNER_ID:
        return True
    return any(role.name == ROLE_AUTORISE for role in getattr(member, "roles", []))


def is_owner_or_crown():
    """Autorise le owner OU tout membre possédant le rôle 👑."""
    async def predicate(ctx):
        return a_le_role_autorise(ctx.author)
    return commands.check(predicate)


# =========================
# CREATION DES FICHIERS DE DONNEES
# =========================
if not os.path.exists(FICHIER_STOCK):
    with open(FICHIER_STOCK, "w", encoding="utf-8") as f:
        json.dump([], f)

if not os.path.exists(FICHIER_CONFIG):
    with open(FICHIER_CONFIG, "w", encoding="utf-8") as f:
        json.dump({"salon": None}, f, indent=4)

if not os.path.exists(FICHIER_NOTIME):
    with open(FICHIER_NOTIME, "w", encoding="utf-8") as f:
        json.dump([], f)


# =========================
# GESTION STOCK
# =========================
def lire_stock():
    with open(FICHIER_STOCK, "r", encoding="utf-8") as f:
        return json.load(f)


def sauver_stock(data):
    with open(FICHIER_STOCK, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# =========================
# GESTION CONFIG SALON
# =========================
def lire_config():
    with open(FICHIER_CONFIG, "r", encoding="utf-8") as f:
        return json.load(f)


def sauver_config(data):
    with open(FICHIER_CONFIG, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def bon_serveur(ctx_or_interaction):
    """Vérifie que la commande est utilisée sur le serveur autorisé."""
    guild = ctx_or_interaction.guild
    return guild is not None and guild.id == SERVEUR_AUTORISE


# =========================
# GESTION LISTE "NO COOLDOWN" (+gen)
# =========================
def lire_notime():
    if not os.path.exists(FICHIER_NOTIME):
        return []
    with open(FICHIER_NOTIME, "r", encoding="utf-8") as f:
        return json.load(f)


def sauver_notime(data):
    with open(FICHIER_NOTIME, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


# =========================
# GESTION CONFIG SYSTEME FICHIER
# =========================
def charger_config_fichiers():
    if not os.path.exists(CONFIG_FICHIERS_PATH):
        return {}
    try:
        with open(CONFIG_FICHIERS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def sauvegarder_config_fichiers(config):
    with open(CONFIG_FICHIERS_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def slug(nom: str) -> str:
    return "fichier_" + "".join(c if c.isalnum() else "_" for c in nom.lower())


# =========================
# VUE AVEC LES BOUTONS (systeme +fichier)
# =========================
class VueFichiers(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        config = charger_config_fichiers()

        for nom in NOMS_FICHIERS:
            dispo = nom in config
            bouton = discord.ui.Button(
                label=nom,
                style=discord.ButtonStyle.secondary,
                custom_id=slug(nom),
                disabled=not dispo,
            )
            bouton.callback = self._callback_factory(nom)
            self.add_item(bouton)

    def _callback_factory(self, nom):
        async def callback(interaction: discord.Interaction):
            await interaction.response.defer(ephemeral=True, thinking=True)

            if interaction.user.id != OWNER_ID:
                await interaction.followup.send(
                    "❌ Cette commande ne t'appartient pas.", ephemeral=True
                )
                return

            config = charger_config_fichiers()
            infos = config.get(nom)
            if not infos:
                await interaction.followup.send(
                    "⚠️ Ce fichier n'est pas encore configuré.", ephemeral=True
                )
                return

            chemin = infos["chemin"]
            if not os.path.exists(chemin):
                await interaction.followup.send(
                    "❌ Fichier introuvable sur le disque, reconfigure-le avec +set-fichier.",
                    ephemeral=True,
                )
                return

            try:
                await interaction.user.send(
                    content=f"📁 Voici le fichier **{nom}** :",
                    file=discord.File(chemin, filename=infos["nom_fichier"]),
                )
                await interaction.followup.send(
                    "✅ Fichier envoyé en MP !", ephemeral=True
                )
            except discord.Forbidden:
                await interaction.followup.send(
                    "❌ Impossible de t'envoyer un MP (vérifie que tes MP sont ouverts).",
                    ephemeral=True,
                )
            except Exception as e:
                await interaction.followup.send(
                    f"❌ Erreur inattendue : {e}", ephemeral=True
                )

        return callback


# =========================
# READY
# =========================
@bot.event
async def on_ready():
    synced = await bot.tree.sync()
    bot.add_view(VueFichiers())  # ré-enregistre les boutons persistants après redémarrage
    print(f"✅ {bot.user} connecté ! (ID: {bot.user.id})")
    print(f"{len(synced)} commande(s) slash synchronisée(s) : {[c.name for c in synced]}")


# =========================
# RESTRICTION GLOBALE AU SERVEUR AUTORISÉ
# =========================
@bot.event
async def on_guild_join(guild):
    """Le bot quitte automatiquement tout serveur qui n'est pas le serveur autorisé."""
    if guild.id != SERVEUR_AUTORISE:
        print(f"⚠️ Serveur non autorisé détecté ({guild.name} / {guild.id}), départ automatique.")
        await guild.leave()


@bot.check
async def verrouillage_serveur(ctx):
    """Bloque TOUTES les commandes préfixe (+xxx) hors du serveur autorisé."""
    return ctx.guild is not None and ctx.guild.id == SERVEUR_AUTORISE


async def verrouillage_serveur_slash(interaction: discord.Interaction) -> bool:
    """Bloque TOUTES les commandes slash (/xxx) hors du serveur autorisé."""
    autorise = interaction.guild is not None and interaction.guild.id == SERVEUR_AUTORISE
    if not autorise and not interaction.response.is_done():
        await interaction.response.send_message(
            "❌ Ce bot n'est pas autorisé sur ce serveur.",
            ephemeral=True
        )
    return autorise


bot.tree.interaction_check = verrouillage_serveur_slash


# ==================================================
# +ban
# ==================================================
@bot.command(name="ban")
@is_owner_or_crown()
async def ban(ctx, member: discord.Member = None, *, raison: str = "Aucune raison fournie"):
    if member is None:
        await ctx.reply("Utilisation : `+ban @user [raison]`")
        return

    if member.top_role >= ctx.guild.me.top_role:
        await ctx.reply("Je ne peux pas bannir ce membre (rôle trop haut).")
        return

    try:
        await member.ban(reason=f"Banni par {ctx.author} — {raison}")
        await ctx.reply(f"🔨 {member.mention} a été banni. Raison : {raison}")
    except discord.Forbidden:
        await ctx.reply("Je n'ai pas la permission de faire ça.")
    except discord.HTTPException:
        await ctx.reply("Erreur lors du bannissement.")


@ban.error
async def ban_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.reply("❌ Tu n'as pas la permission d'utiliser cette commande.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Membre introuvable.")


# ==================================================
# +addrole (donne un rôle par son nom)
# ==================================================
@bot.command(name="addrole")
@is_owner_or_crown()
async def addrole(ctx, member: discord.Member = None, *, nomrole: str = None):
    if member is None or nomrole is None:
        await ctx.reply('Utilisation : `+addrole @user "nomdurole"`')
        return

    role = discord.utils.get(ctx.guild.roles, name=nomrole)
    if role is None:
        await ctx.reply(f"❌ Le rôle **{nomrole}** n'existe pas sur ce serveur.")
        return

    if role >= ctx.guild.me.top_role:
        await ctx.reply("Je ne peux pas attribuer ce rôle (trop haut dans la hiérarchie).")
        return

    if role in member.roles:
        await ctx.reply(f"{member.mention} a déjà le rôle **{role.name}**.")
        return

    try:
        await member.add_roles(role, reason=f"Rôle ajouté par {ctx.author}")
        await ctx.reply(f"✅ Le rôle **{role.name}** a été donné à {member.mention}.")
    except discord.Forbidden:
        await ctx.reply("Je n'ai pas la permission de faire ça.")
    except discord.HTTPException:
        await ctx.reply("Erreur lors de l'ajout du rôle.")


@addrole.error
async def addrole_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.reply("❌ Tu n'as pas la permission d'utiliser cette commande.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Membre introuvable.")


# ==================================================
# +deleterole (retire tous les rôles sauf "👤 • Membre")
# ==================================================
@bot.command(name="deleterole")
@is_owner_or_crown()
async def deleterole(ctx, member: discord.Member = None):
    if member is None:
        await ctx.reply("Utilisation : `+deleterole @user`")
        return

    if member.top_role >= ctx.guild.me.top_role:
        await ctx.reply("Je ne peux pas retirer les rôles de ce membre (rôle trop haut).")
        return

    roles_to_remove = [
        role for role in member.roles
        if role != ctx.guild.default_role and role.name != ROLE_MEMBRE_DE_BASE
    ]

    if not roles_to_remove:
        await ctx.reply(f"{member.mention} n'a aucun rôle à retirer.")
        return

    try:
        await member.remove_roles(*roles_to_remove, reason=f"Rôles retirés par {ctx.author}")
        await ctx.reply(
            f"✅ Tous les rôles de {member.mention} ont été retirés "
            f"(sauf **{ROLE_MEMBRE_DE_BASE}**)."
        )
    except discord.Forbidden:
        await ctx.reply("Je n'ai pas la permission de faire ça.")
    except discord.HTTPException:
        await ctx.reply("Erreur lors du retrait des rôles.")


@deleterole.error
async def deleterole_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.reply("❌ Tu n'as pas la permission d'utiliser cette commande.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Membre introuvable.")


# ==================================================
# +clear (supprime un nombre de messages)
# ==================================================
@bot.command(name="clear")
@is_owner_or_crown()
async def clear(ctx, nombre: int = None):
    if nombre is None or nombre <= 0:
        await ctx.reply("Utilisation : `+clear nombre` (nombre > 0)")
        return

    try:
        # +1 pour supprimer aussi le message de commande lui-même
        supprimes = await ctx.channel.purge(limit=nombre + 1)
        confirmation = await ctx.send(f"🧹 {len(supprimes) - 1} message(s) supprimé(s).")
        await asyncio.sleep(3)
        await confirmation.delete()
    except discord.Forbidden:
        await ctx.reply("Je n'ai pas la permission de supprimer des messages ici.")
    except discord.HTTPException:
        await ctx.reply("Erreur lors de la suppression des messages.")


@clear.error
async def clear_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.reply("❌ Tu n'as pas la permission d'utiliser cette commande.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Nombre invalide.")


# ==================================================
# +addnotime (retire le cooldown de +gen pour un membre)
# ==================================================
@bot.command(name="addnotime")
@is_owner_or_crown()
async def addnotime(ctx, member: discord.Member = None):
    if member is None:
        await ctx.reply("Utilisation : `+addnotime @user`")
        return

    notime = lire_notime()
    if member.id in notime:
        await ctx.reply(f"{member.mention} n'a déjà plus de cooldown sur `+gen`.")
        return

    notime.append(member.id)
    sauver_notime(notime)
    await ctx.reply(f"✅ {member.mention} n'a plus de cooldown sur `+gen`.")


@addnotime.error
async def addnotime_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.reply("❌ Tu n'as pas la permission d'utiliser cette commande.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Membre introuvable.")


# ==================================================
# +retirenotime (remet le cooldown de +gen pour un membre)
# ==================================================
@bot.command(name="retirenotime")
@is_owner_or_crown()
async def retirenotime(ctx, member: discord.Member = None):
    if member is None:
        await ctx.reply("Utilisation : `+retirenotime @user`")
        return

    notime = lire_notime()
    if member.id not in notime:
        await ctx.reply(f"{member.mention} a déjà le cooldown normal sur `+gen`.")
        return

    notime.remove(member.id)
    sauver_notime(notime)
    await ctx.reply(f"✅ Le cooldown de `+gen` a été remis pour {member.mention}.")


@retirenotime.error
async def retirenotime_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.reply("❌ Tu n'as pas la permission d'utiliser cette commande.")
    elif isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Membre introuvable.")


# ==================================================
# +gen (avec cooldown 1min58, sauf pour toi / rôle 👑 / liste notime)
# ==================================================
def cooldown_gen(ctx):
    if ctx.author.id == OWNER_ID:
        return None  # pas de cooldown pour toi

    notime = lire_notime()
    if ctx.author.id in notime:
        return None  # pas de cooldown pour les membres ajoutés via +addnotime

    return commands.Cooldown(1, 118)  # 1 utilisation / 118s pour les autres


@bot.command()
@commands.dynamic_cooldown(cooldown_gen, commands.BucketType.user)
async def gen(ctx):
    if not bon_serveur(ctx):
        await ctx.send("❌ Cette commande n'est pas autorisée sur ce serveur.")
        return

    config = lire_config()
    salon_autorise = config["salon"]

    if salon_autorise is not None and ctx.channel.id != salon_autorise:
        await ctx.send("❌ Commande non autorisée dans ce salon.")
        return

    stock = lire_stock()

    if not stock:
        await ctx.send("❌ Plus de stock disponible.")
        return

    message = random.choice(stock)
    stock.remove(message)
    sauver_stock(stock)

    try:
        await ctx.author.send(message)
        await ctx.send(f"✅ {ctx.author.mention}, regarde tes MP !")
    except discord.Forbidden:
        stock.append(message)
        sauver_stock(stock)
        await ctx.send(
            f"❌ {ctx.author.mention}, je n'ai pas pu t'envoyer de MP. "
            "Vérifie que tes messages privés sont ouverts."
        )


@gen.error
async def gen_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        secondes = int(error.retry_after)
        minutes = secondes // 60
        sec = secondes % 60
        await ctx.send(f"⏳ Attends encore {minutes}m{sec}s avant de refaire +gen.")
    else:
        raise error


# ==================================================
# +stock
# ==================================================
@bot.command()
async def stock(ctx):
    if not bon_serveur(ctx):
        await ctx.send("❌ Cette commande n'est pas autorisée sur ce serveur.")
        return

    nombre = len(lire_stock())
    await ctx.send(f"📦 Il reste **{nombre}** compte(s) en stock.")


# =========================
# MODAL AJOUT STOCK
# =========================
class AddModal(discord.ui.Modal, title="Ajouter du stock"):

    messages = discord.ui.TextInput(
        label="Messages",
        placeholder="Un message par ligne",
        style=discord.TextStyle.paragraph,
        max_length=4000
    )

    async def on_submit(self, interaction: discord.Interaction):
        stock_data = lire_stock()

        nouveaux = [
            ligne.strip()
            for ligne in self.messages.value.splitlines()
            if ligne.strip()
        ]

        stock_data.extend(nouveaux)
        sauver_stock(stock_data)

        embed = discord.Embed(
            title="✅ Stock ajouté",
            description=(
                f"**{len(nouveaux)}** élément(s) ajouté(s).\n\n"
                f"📦 Stock actuel : **{len(stock_data)}**"
            ),
            color=discord.Color.green()
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)


# =========================
# BOUTONS AJOUT
# =========================
class AddView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="📝 Ajouter en message", style=discord.ButtonStyle.green)
    async def ajouter_message(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AddModal())

    @discord.ui.button(label="📄 Ajouter en fichier", style=discord.ButtonStyle.blurple)
    async def ajouter_fichier(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "📄 **Envoie maintenant un fichier `.txt` dans ce salon.**\n\n"
            "• 1 mot ou message par ligne.\n"
            "• Tu as **60 secondes**.",
            ephemeral=True
        )

        def check(message):
            return (
                message.author == interaction.user
                and message.channel == interaction.channel
                and len(message.attachments) > 0
            )

        try:
            msg = await interaction.client.wait_for("message", timeout=60, check=check)
        except asyncio.TimeoutError:
            return await interaction.followup.send("⏰ Temps écoulé.", ephemeral=True)

        fichier = msg.attachments[0]

        if not fichier.filename.endswith(".txt"):
            return await interaction.followup.send(
                "❌ Le fichier doit être au format `.txt`.",
                ephemeral=True
            )

        try:
            contenu = (await fichier.read()).decode("utf-8")
        except UnicodeDecodeError:
            return await interaction.followup.send(
                "❌ Le fichier doit être encodé en UTF-8.",
                ephemeral=True
            )

        lignes = [ligne.strip() for ligne in contenu.splitlines() if ligne.strip()]

        stock_data = lire_stock()
        stock_data.extend(lignes)
        sauver_stock(stock_data)

        await interaction.followup.send(
            f"✅ **{len(lignes)}** élément(s) ajouté(s).\n"
            f"📦 Stock actuel : **{len(stock_data)}**",
            ephemeral=True
        )


# ==================================================
# /add
# ==================================================
@bot.tree.command(
    name="add",
    description="Ajouter du stock"
)
@app_commands.checks.has_permissions(administrator=True)
async def add(interaction: discord.Interaction):
    if not bon_serveur(interaction):
        await interaction.response.send_message(
            "❌ Cette commande n'est pas autorisée sur ce serveur.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="📦 Ajout de stock",
        description=(
            "**Choisis une méthode d'ajout :**\n\n"
            "📝 **Ajouter en message**\n"
            "Ajoute plusieurs messages (1 par ligne).\n\n"
            "📄 **Ajouter en fichier**\n"
            "Importe un fichier `.txt` contenant un mot ou un message par ligne."
        ),
        color=discord.Color.blurple()
    )

    await interaction.response.send_message(embed=embed, view=AddView(), ephemeral=True)


@add.error
async def add_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "❌ Tu dois être administrateur.",
            ephemeral=True
        )


# ==================================================
# +choice (réservé au propriétaire, serveur autorisé uniquement)
# ==================================================
@bot.command()
async def choice(ctx, nombre: int):
    if ctx.author.id != OWNER_ID:
        await ctx.send("❌ Tu n'as pas la permission d'utiliser cette commande.")
        return

    if not bon_serveur(ctx):
        await ctx.send("❌ Cette commande n'est pas autorisée sur ce serveur.")
        return

    if nombre <= 0:
        await ctx.send("❌ Le nombre doit être supérieur à 0.")
        return

    stock_data = lire_stock()

    if not stock_data:
        await ctx.send("❌ Le stock est vide.")
        return

    nombre = min(nombre, len(stock_data))
    messages_choisis = random.sample(stock_data, nombre)

    for message in messages_choisis:
        stock_data.remove(message)
    sauver_stock(stock_data)

    contenu_fichier = "\n".join(messages_choisis)
    fichier_bytes = io.BytesIO(contenu_fichier.encode("utf-8"))
    fichier_discord = discord.File(fichier_bytes, filename="stock_choisi.txt")

    try:
        await ctx.author.send(
            f"📦 Voici les {nombre} compte(s) choisi(s) :",
            file=fichier_discord
        )
        await ctx.send(f"✅ {ctx.author.mention}, regarde tes MP !")
    except discord.Forbidden:
        for message in messages_choisis:
            stock_data.append(message)
        sauver_stock(stock_data)
        await ctx.send(
            f"❌ {ctx.author.mention}, je n'ai pas pu t'envoyer de MP. "
            "Vérifie que tes messages privés sont ouverts."
        )
        
@bot.command()
async def statvoc(ctx):
    total = 0
    for channel in ctx.guild.voice_channels:
        total += len(channel.members)
    await ctx.send(f"👥 En vocal: {total}")
    
@bot.command()
async def lock(ctx):
    overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = False
    await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)

    # Verrouille aussi les rôles qui ont une permission spécifique d'écrire
    for target, perms in ctx.channel.overwrites.items():
        if perms.send_messages:
            perms.send_messages = False
            await ctx.channel.set_permissions(target, overwrite=perms)

    await ctx.send("🔒 Le salon a été verrouillé, plus personne ne peut écrire.")

@bot.command()
async def unlock(ctx):
    overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
    overwrite.send_messages = None
    await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)

    # Réinitialise aussi les rôles qui avaient été verrouillés
    for target, perms in ctx.channel.overwrites.items():
        if perms.send_messages is False:
            perms.send_messages = None
            await ctx.channel.set_permissions(target, overwrite=perms)

    await ctx.send("🔓 Le salon a été déverrouillé, tout le monde peut écrire à nouveau.")


bot.run(os.getenv("TOKEN"))
