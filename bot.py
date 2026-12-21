
import discord
from discord import app_commands
from discord.ext import commands
import os
import random
import asyncio

TOKEN = os.getenv("BINGO_TOKEN")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

PERSONAGENS = [
    "Ichigo", "Rukia", "Uryu", "Renji",
    "Byakuya", "Aizen", "Gin", "Toshiro",
    "Yoruichi", "Kenpachi", "Urahara", "Orihime",
    "Shunsui", "Soi Fon", "Grimmjow", "Ulquiorra",
    "Mayuri", "Komamura", "Nelliel", "Yhwach",
    "Jugram", "Bazz-B", "Gremmy", "Lille Barro"
]

# Cada canal terá sua própria partida
PARTIDAS = {}

TEMPO_SORTEIO = 15


class Bingo:
    def __init__(self):
        self.jogadores = {}
        self.sorteados = []
        self.ativo = False
        self.tarefa = None

    def adicionar(self, jogador):
        if jogador in self.jogadores:
            return False

        cartela = random.sample(PERSONAGENS, 12)

        self.jogadores[jogador] = {
            "cartela": cartela,
            "marcados": set()
        }

        return True


bingo = app_commands.Group(
    name="bingo",
    description="Comandos do Bleach Bingo"
)


@bingo.command(name="criar", description="Criar uma partida")
async def criar(interaction: discord.Interaction):

    canal = interaction.channel_id

    if canal in PARTIDAS:
        await interaction.response.send_message(
            "Já existe uma partida neste canal!",
            ephemeral=True
        )
        return

    PARTIDAS[canal] = Bingo()

    embed = discord.Embed(
        title="🎴 BLEACH BINGO",
        description=(
            "Uma nova partida foi criada!\n\n"
            "Use `/bingo entrar` para participar.\n"
            "O organizador poderá iniciar com `/bingo iniciar`."
        ),
        color=discord.Color.blue()
    )

    await interaction.response.send_message(embed=embed)


@bingo.command(name="entrar", description="Entrar na partida")
async def entrar(interaction: discord.Interaction):

    partida = PARTIDAS.get(interaction.channel_id)

    if partida is None or partida.ativo:
        await interaction.response.send_message(
            "Não existe uma partida aberta para entrar!",
            ephemeral=True
        )
        return

    sucesso = partida.adicionar(interaction.user.id)

    if not sucesso:
        await interaction.response.send_message(
            "Você já está participando!",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        f"🎴 {interaction.user.mention} entrou no Bleach Bingo!"
    )


@bingo.command(name="cartela", description="Ver sua cartela")
async def cartela(interaction: discord.Interaction):

    partida = PARTIDAS.get(interaction.channel_id)

    if partida is None or interaction.user.id not in partida.jogadores:
        await interaction.response.send_message(
            "Você não está em uma partida!",
            ephemeral=True
        )
        return

    dados = partida.jogadores[interaction.user.id]

    embed = discord.Embed(
        title="🎴 Sua cartela de Bleach",
        color=discord.Color.purple()
    )

    for i, personagem in enumerate(dados["cartela"]):
        marcado = personagem in dados["marcados"]
        simbolo = "✅" if marcado else "⬜"

        embed.add_field(
            name=f"{simbolo} {personagem}",
            value="\u200b",
            inline=True
        )

    await interaction.response.send_message(
        embed=embed,
        ephemeral=True
    )


@bingo.command(name="iniciar", description="Iniciar o sorteio")
async def iniciar(interaction: discord.Interaction):

    partida = PARTIDAS.get(interaction.channel_id)

    if partida is None or partida.ativo:
        await interaction.response.send_message(
            "Não existe uma partida pronta para iniciar!",
            ephemeral=True
        )
        return

    if len(partida.jogadores) == 0:
        await interaction.response.send_message(
            "Ninguém entrou na partida!",
            ephemeral=True
        )
        return

    partida.ativo = True

    await interaction.response.send_message(
        "🔥 **O BLEACH BINGO COMEÇOU!**\n"
        "O primeiro personagem será sorteado em instantes!"
    )

    async def sortear():

        while partida.ativo and len(partida.sorteados) < len(PERSONAGENS):

            await asyncio.sleep(TEMPO_SORTEIO)

            if not partida.ativo:
                break

            restantes = [
                p for p in PERSONAGENS
                if p not in partida.sorteados
            ]

            personagem = random.choice(restantes)
            partida.sorteados.append(personagem)

            for jogador, dados in partida.jogadores.items():
                if personagem in dados["cartela"]:
                    dados["marcados"].add(personagem)

                    if len(dados["marcados"]) == 12:
                        partida.ativo = False

                        membro = interaction.guild.get_member(jogador)

                        await interaction.channel.send(
                            f"🏆 **BINGO!**\n"
                            f"{membro.mention if membro else jogador} "
                            f"venceu o Bleach Bingo!\n"
                            f"Personagens sorteados: {len(partida.sorteados)}"
                        )
                        return

            embed = discord.Embed(
                title="🎴 PERSONAGEM SORTEADO!",
                description=f"# {personagem}",
                color=discord.Color.gold()
            )

            embed.set_footer(
                text=f"Personagens sorteados: {len(partida.sorteados)}/{len(PERSONAGENS)}"
            )

            await interaction.channel.send(embed=embed)

        if len(partida.sorteados) == len(PERSONAGENS):
            partida.ativo = False
            await interaction.channel.send(
                "O sorteio terminou! Ninguém completou a cartela."
            )

    partida.tarefa = asyncio.create_task(sortear())


@bingo.command(name="encerrar", description="Encerrar a partida")
async def encerrar(interaction: discord.Interaction):

    partida = PARTIDAS.pop(interaction.channel_id, None)

    if partida is None:
        await interaction.response.send_message(
            "Não existe partida neste canal!",
            ephemeral=True
        )
        return

    partida.ativo = False

    await interaction.response.send_message(
        "🛑 Partida encerrada!"
    )


bot.tree.add_command(bingo)


@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Bleach Bingo conectado como {bot.user}!")
    print("Sistema de bingo carregado!")


if not TOKEN:
    raise RuntimeError("BINGO_TOKEN não foi encontrado!")

bot.run(TOKEN)
