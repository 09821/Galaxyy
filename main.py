import discord
from discord.ext import commands, tasks
import os
import json
from datetime import datetime, timedelta
import asyncio

# ID do usuário autorizado
AUTHORIZED_USER_ID = 1451570927711158313

# Configurações do bot
CONFIG = {
    "source_server_id": 1448597315207299126,
    "source_channel_id": 1448604275323306116,
    "target_server_id": 1455657852562571297,
    "target_channel_id": 1456074927907143912,
    "bot_active": False,
    "start_time": None
}

# Tempo de uptime do Replit (aproximadamente 12 horas)
UPTIME_HOURS = 12

# Intents
intents = discord.Intents.all()
bot = commands.Bot(command_prefix=["!", "/"], intents=intents)

startup_sent = False

def is_authorized():
    """Decorator para verificar se o usuário é autorizado"""
    async def predicate(ctx):
        if ctx.author.id != AUTHORIZED_USER_ID:
            await ctx.send("❌ Você não tem permissão para usar este comando!")
            return False
        return True
    return commands.check(predicate)

def get_remaining_time():
    """Calcula o tempo restante até o bot desligar"""
    if CONFIG["start_time"] is None:
        return "N/A"
    
    elapsed = datetime.now() - CONFIG["start_time"]
    remaining = timedelta(hours=UPTIME_HOURS) - elapsed
    
    if remaining.total_seconds() <= 0:
        return "Reiniciando em breve..."
    
    hours = int(remaining.total_seconds() // 3600)
    minutes = int((remaining.total_seconds() % 3600) // 60)
    seconds = int(remaining.total_seconds() % 60)
    
    return f"{hours}h {minutes}m {seconds}s"

@bot.event
async def on_ready():
    global startup_sent
    print(f'✅ Bot conectado como {bot.user}')
    print(f'🆔 ID do Bot: {bot.user.id}')
    print(f'👤 Usuário autorizado: {AUTHORIZED_USER_ID}')
    print(f'\n📊 SERVIDORES CONECTADOS:')
    for guild in bot.guilds:
        print(f'  - {guild.name} (ID: {guild.id})')
    
    # Verifica se o bot está nos servidores necessários
    source_guild = bot.get_guild(CONFIG["source_server_id"])
    target_guild = bot.get_guild(CONFIG["target_server_id"])
    
    if source_guild:
        print(f'\n✅ Servidor ORIGEM encontrado: {source_guild.name}')
        source_channel = source_guild.get_channel(CONFIG["source_channel_id"])
        if source_channel:
            print(f'✅ Canal ORIGEM encontrado: #{source_channel.name}')
        else:
            print(f'❌ Canal ORIGEM não encontrado! ID: {CONFIG["source_channel_id"]}')
    else:
        print(f'\n❌ Servidor ORIGEM não encontrado! ID: {CONFIG["source_server_id"]}')
        print('⚠️ Certifique-se de que o bot está no servidor!')
    
    if target_guild:
        print(f'✅ Servidor DESTINO encontrado: {target_guild.name}')
        target_channel = target_guild.get_channel(CONFIG["target_channel_id"])
        if target_channel:
            print(f'✅ Canal DESTINO encontrado: #{target_channel.name}')
        else:
            print(f'❌ Canal DESTINO não encontrado! ID: {CONFIG["target_channel_id"]}')
    else:
        print(f'❌ Servidor DESTINO não encontrado! ID: {CONFIG["target_server_id"]}')
        print('⚠️ Certifique-se de que o bot está no servidor!')
    
    # Define o tempo de início
    if CONFIG["start_time"] is None:
        CONFIG["start_time"] = datetime.now()
    
    # Enviar mensagem de startup em todos os servidores
    if not startup_sent:
        await send_startup_message()
        startup_sent = True
    
    # Iniciar contador de tempo
    if not time_counter.is_running():
        time_counter.start()
    
    # Iniciar auto-restart
    if not auto_restart_check.is_running():
        auto_restart_check.start()

async def send_startup_message():
    """Envia mensagem de inicialização em todos os servidores"""
    embed = discord.Embed(
        title="🚀 Galaxy Scripts Bot Online!",
        description="O bot de espelhamento está ativo e pronto para uso!",
        color=0x00ff00
    )
    embed.add_field(name="📊 Status", value="✅ Operacional", inline=True)
    embed.add_field(name="🔄 Sistema", value="✅ Ativo", inline=True)
    embed.add_field(name="⚡ Ping", value=f"{round(bot.latency * 1000)}ms", inline=True)
    embed.add_field(name="⏱️ Tempo até desligar", value=get_remaining_time(), inline=False)
    embed.add_field(name="📝 Comandos", value="`!start` - Iniciar cópia\n`!stop` - Parar cópia\n`!status` - Ver status", inline=False)
    embed.set_footer(text="Galaxy Scripts • Sistema Automático de Espelhamento")
    embed.timestamp = discord.utils.utcnow()
    
    for guild in bot.guilds:
        try:
            # Procura o canal geral ou primeiro canal com permissão
            channel = None
            for ch in guild.text_channels:
                if ch.permissions_for(guild.me).send_messages:
                    channel = ch
                    break
            
            if channel:
                await channel.send("@everyone @here Bot Galaxy Scripts on!", embed=embed)
                print(f"✅ Mensagem de startup enviada em: {guild.name}")
        except Exception as e:
            print(f"❌ Erro ao enviar startup em {guild.name}: {e}")

@bot.event
async def on_message(message):
    # SEMPRE processa comandos primeiro
    await bot.process_commands(message)
    
    # Ignora mensagens do próprio bot para evitar loops
    if message.author.id == bot.user.id:
        return
    
    # DEBUG: Log de todas as mensagens recebidas no canal monitorado
    if message.channel.id == CONFIG["source_channel_id"]:
        print(f'\n🔍 MENSAGEM DETECTADA no canal monitorado!')
        print(f'   Autor: {message.author} (ID: {message.author.id})')
        print(f'   Canal: #{message.channel.name} (ID: {message.channel.id})')
        print(f'   Servidor: {message.guild.name} (ID: {message.guild.id})')
        print(f'   Conteúdo: {message.content[:50]}...' if len(message.content) > 50 else f'   Conteúdo: {message.content}')
        print(f'   Bot ativo: {CONFIG["bot_active"]}')
    
    # Verifica se o bot está ativo
    if not CONFIG["bot_active"]:
        return
    
    # Verifica se a mensagem é do servidor E canal corretos
    if message.guild and message.guild.id == CONFIG["source_server_id"] and message.channel.id == CONFIG["source_channel_id"]:
        print(f'✅ CONDIÇÕES ATENDIDAS! Iniciando espelhamento...')
        
        try:
            # Busca o servidor de destino
            target_guild = bot.get_guild(CONFIG["target_server_id"])
            if not target_guild:
                print(f"❌ Servidor de destino não encontrado: {CONFIG['target_server_id']}")
                return
            
            # Busca o canal de destino
            target_channel = target_guild.get_channel(CONFIG["target_channel_id"])
            if not target_channel:
                print(f"❌ Canal de destino não encontrado: {CONFIG['target_channel_id']}")
                return
            
            print(f'📤 Enviando para: {target_guild.name} -> #{target_channel.name}')
            
            # Prepara o conteúdo
            content = message.content
            embeds = message.embeds.copy() if message.embeds else []
            
            # Copia anexos
            files = []
            for attachment in message.attachments:
                try:
                    file = await attachment.to_file()
                    files.append(file)
                except Exception as e:
                    print(f"⚠️ Erro ao copiar anexo: {e}")
            
            # Informações do autor
            author_info = f"**{message.author.name}**"
            if message.author.bot:
                author_info += " `[BOT]`"
            if message.webhook_id:
                author_info += " `[WEBHOOK]`"
            
            # Adiciona avatar do autor
            author_info = f"{author_info}\n{message.author.avatar.url if message.author.avatar else ''}"
            
            # Monta o conteúdo final
            if content:
                final_content = f"{author_info}\n\n{content}"
            else:
                final_content = author_info
            
            # Envia a mensagem
            sent_message = await target_channel.send(
                content=final_content,
                embeds=embeds if embeds else None,
                files=files if files else None
            )
            
            print(f'✅ Mensagem espelhada com sucesso! ID: {sent_message.id}')
            print(f'   De: {message.author.name}')
            print(f'   Embeds: {len(embeds)}')
            print(f'   Anexos: {len(files)}')
        
        except discord.Forbidden:
            print(f"❌ Sem permissão para enviar mensagens no canal de destino!")
        except discord.HTTPException as e:
            print(f"❌ Erro HTTP ao enviar mensagem: {e}")
        except Exception as e:
            print(f"❌ Erro inesperado ao espelhar mensagem: {type(e).__name__}: {e}")

@bot.command(name='start')
@is_authorized()
async def start_mirror(ctx):
    """Inicia o espelhamento de mensagens"""
    if CONFIG["bot_active"]:
        await ctx.send("⚠️ O bot já está ativo!")
        return
    
    CONFIG["bot_active"] = True
    
    # Verifica se os servidores/canais existem
    source_guild = bot.get_guild(CONFIG["source_server_id"])
    target_guild = bot.get_guild(CONFIG["target_server_id"])
    
    source_channel_name = "Não encontrado"
    target_channel_name = "Não encontrado"
    
    if source_guild:
        source_channel = source_guild.get_channel(CONFIG["source_channel_id"])
        if source_channel:
            source_channel_name = f"#{source_channel.name}"
    
    if target_guild:
        target_channel = target_guild.get_channel(CONFIG["target_channel_id"])
        if target_channel:
            target_channel_name = f"#{target_channel.name}"
    
    embed = discord.Embed(
        title="✅ Espelhamento Iniciado!",
        description="O bot começou a copiar mensagens de **TODOS** (webhooks, bots, pessoas).",
        color=0x00ff00
    )
    embed.add_field(
        name="📥 Origem", 
        value=f"Servidor: `{source_guild.name if source_guild else 'Não encontrado'}`\nCanal: `{source_channel_name}`\nID: `{CONFIG['source_channel_id']}`", 
        inline=False
    )
    embed.add_field(
        name="📤 Destino", 
        value=f"Servidor: `{target_guild.name if target_guild else 'Não encontrado'}`\nCanal: `{target_channel_name}`\nID: `{CONFIG['target_channel_id']}`", 
        inline=False
    )
    embed.add_field(name="⏱️ Tempo restante", value=get_remaining_time(), inline=False)
    embed.set_footer(text="Use !stop para parar • Aguardando mensagens...")
    
    await ctx.send(embed=embed)
    print(f"\n🟢 ESPELHAMENTO INICIADO por {ctx.author}")
    print(f"   Monitorando: Canal ID {CONFIG['source_channel_id']}")
    print(f"   Enviando para: Canal ID {CONFIG['target_channel_id']}")

@bot.command(name='stop')
@is_authorized()
async def stop_mirror(ctx):
    """Para o espelhamento de mensagens"""
    if not CONFIG["bot_active"]:
        await ctx.send("⚠️ O bot já está inativo!")
        return
    
    CONFIG["bot_active"] = False
    
    embed = discord.Embed(
        title="🛑 Espelhamento Parado!",
        description="O bot parou de copiar mensagens.",
        color=0xff0000
    )
    embed.add_field(name="ℹ️ Info", value="Use `!start` para reativar o espelhamento", inline=False)
    embed.set_footer(text="Bot em standby")
    
    await ctx.send(embed=embed)
    print(f"\n🔴 ESPELHAMENTO PARADO por {ctx.author}")

@bot.command(name='status')
@is_authorized()
async def check_status(ctx):
    """Verifica o status atual do bot"""
    status_emoji = "🟢" if CONFIG["bot_active"] else "🔴"
    status_text = "Ativo" if CONFIG["bot_active"] else "Inativo"
    
    # Verifica canais
    source_guild = bot.get_guild(CONFIG["source_server_id"])
    target_guild = bot.get_guild(CONFIG["target_server_id"])
    
    source_status = "❌ Não encontrado"
    target_status = "❌ Não encontrado"
    
    if source_guild:
        source_channel = source_guild.get_channel(CONFIG["source_channel_id"])
        if source_channel:
            source_status = f"✅ #{source_channel.name}"
    
    if target_guild:
        target_channel = target_guild.get_channel(CONFIG["target_channel_id"])
        if target_channel:
            target_status = f"✅ #{target_channel.name}"
    
    embed = discord.Embed(
        title=f"{status_emoji} Status do Bot",
        description=f"Estado atual: **{status_text}**",
        color=0x00ff00 if CONFIG["bot_active"] else 0xff0000
    )
    embed.add_field(name="⚡ Ping", value=f"{round(bot.latency * 1000)}ms", inline=True)
    embed.add_field(name="🌐 Servidores", value=f"{len(bot.guilds)}", inline=True)
    embed.add_field(name="⏱️ Tempo restante", value=get_remaining_time(), inline=True)
    embed.add_field(name="📥 Canal Origem", value=source_status, inline=True)
    embed.add_field(name="📤 Canal Destino", value=target_status, inline=True)
    embed.set_footer(text="Galaxy Scripts Bot")
    embed.timestamp = discord.utils.utcnow()
    
    await ctx.send(embed=embed)

@bot.command(name='test')
@is_authorized()
async def test_connection(ctx):
    """Testa a conexão com os canais"""
    source_guild = bot.get_guild(CONFIG["source_server_id"])
    target_guild = bot.get_guild(CONFIG["target_server_id"])
    
    result = "🔍 **TESTE DE CONEXÃO**\n\n"
    
    if source_guild:
        result += f"✅ Servidor origem: {source_guild.name}\n"
        source_channel = source_guild.get_channel(CONFIG["source_channel_id"])
        if source_channel:
            result += f"✅ Canal origem: #{source_channel.name}\n"
        else:
            result += f"❌ Canal origem não encontrado (ID: {CONFIG['source_channel_id']})\n"
    else:
        result += f"❌ Servidor origem não encontrado (ID: {CONFIG['source_server_id']})\n"
    
    result += "\n"
    
    if target_guild:
        result += f"✅ Servidor destino: {target_guild.name}\n"
        target_channel = target_guild.get_channel(CONFIG["target_channel_id"])
        if target_channel:
            result += f"✅ Canal destino: #{target_channel.name}\n"
            
            # Testa permissões
            perms = target_channel.permissions_for(target_guild.me)
            result += f"\n📋 **Permissões no canal destino:**\n"
            result += f"  • Enviar mensagens: {'✅' if perms.send_messages else '❌'}\n"
            result += f"  • Incorporar links: {'✅' if perms.embed_links else '❌'}\n"
            result += f"  • Anexar arquivos: {'✅' if perms.attach_files else '❌'}\n"
        else:
            result += f"❌ Canal destino não encontrado (ID: {CONFIG['target_channel_id']})\n"
    else:
        result += f"❌ Servidor destino não encontrado (ID: {CONFIG['target_server_id']})\n"
    
    await ctx.send(result)

@tasks.loop(minutes=1)
async def time_counter():
    """Atualiza o contador de tempo a cada minuto"""
    remaining = get_remaining_time()
    print(f"⏱️ Tempo restante: {remaining} | Bot ativo: {CONFIG['bot_active']}")

@tasks.loop(minutes=5)
async def auto_restart_check():
    """Verifica se está próximo do limite e prepara para reiniciar"""
    if CONFIG["start_time"] is None:
        return
    
    elapsed = datetime.now() - CONFIG["start_time"]
    remaining = timedelta(hours=UPTIME_HOURS) - elapsed
    
    # Se faltam menos de 10 minutos, avisa
    if remaining.total_seconds() <= 600 and remaining.total_seconds() > 0:
        print(f"⚠️ AVISO: Bot vai reiniciar em {get_remaining_time()}")
    
    # Se passou do tempo, reinicia
    if remaining.total_seconds() <= 0:
        print("🔄 Reiniciando bot...")
        CONFIG["start_time"] = datetime.now()
        await asyncio.sleep(3)
        print("✅ Bot reiniciado!")

@time_counter.before_loop
async def before_time_counter():
    await bot.wait_until_ready()

@auto_restart_check.before_loop
async def before_auto_restart():
    await bot.wait_until_ready()

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        return
    elif isinstance(error, commands.CommandNotFound):
        return
    else:
        print(f"❌ Erro no comando: {error}")
        await ctx.send(f"❌ Ocorreu um erro: {str(error)}")

if __name__ == "__main__":
    TOKEN = os.getenv('TOKEN')
    if not TOKEN:
        print("❌ TOKEN não encontrado! Configure no Replit Secrets.")
    else:
        print("🚀 Iniciando Galaxy Scripts Bot...")
        bot.run(TOKEN)
