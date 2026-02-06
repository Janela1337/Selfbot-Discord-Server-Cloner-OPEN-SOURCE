# -*- coding: utf-8 -*-
"""
Discord Server Cloner - SELFBOT VERSION v2.0


Desenvolvido por: baited bolota
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import Dict, Optional

import discord
from discord.ext import commands

VERSION = "2.0.0-SELFBOT"

# ============================================================================
# CONFIGURAÇÃO E LOGGING
# ============================================================================

class ColoredFormatter(logging.Formatter):
    """Formatter colorido para logs."""
    
    COLORS = {
        'DEBUG': '\033[36m',
        'INFO': '\033[37m',
        'WARNING': '\033[33m',
        'ERROR': '\033[31m',
        'CRITICAL': '\033[35m',
        'SUCCESS': '\033[32m',
    }
    RESET = '\033[0m'
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        return super().format(record)


class Logger:
    """Sistema de logging."""
    
    def __init__(self, debug_enabled: bool = True):
        self.logger = logging.getLogger("ServerCloner")
        self.logger.setLevel(logging.DEBUG if debug_enabled else logging.INFO)
        self.logger.handlers.clear()
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG if debug_enabled else logging.INFO)
        console_formatter = ColoredFormatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler
        log_file = f'{datetime.now().strftime("%Y-%m-%d")}-clone.log'
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
    
    def debug(self, msg, *args):
        self.logger.debug(msg, *args)
    
    def info(self, msg, *args):
        self.logger.info(msg, *args)
    
    def warning(self, msg, *args):
        self.logger.warning(msg, *args)
    
    def error(self, msg, *args):
        self.logger.error(msg, *args)
    
    def critical(self, msg, *args):
        self.logger.critical(msg, *args)
    
    def success(self, msg, *args):
        self.logger.info(f"\033[32m✓ {msg}\033[0m", *args)


# ============================================================================
# CONFIGURAÇÃO
# ============================================================================

def load_or_create_config():
    """Carrega ou cria configuração."""
    config_path = "config.json"
    
    default_config = {
        "__comment__": "SELFBOT - Use seu token de usuário (não bot token!)",
        "token": "SEU_TOKEN_DE_USUARIO_AQUI",
        "prefix": "!clone",
        "debug": True,
        "clone_settings": {
            "name_syntax": "%original%-copy",
            "clone_delay": 0.5,
            "clear_guild": True,
            "guild_settings": True,
            "icon": True,
            "banner": True,
            "roles": True,
            "channels": True,
            "categories": True,
            "overwrites": True,
            "emoji": True,
            "stickers": False,
            "webhooks": True,
        }
    }
    
    if not os.path.exists(config_path):
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=4, ensure_ascii=False)
        return default_config, True
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f), False


config_values, is_new = load_or_create_config()
logger = Logger(debug_enabled=config_values.get("debug", True))

if is_new:
    logger.error("Config criado! Adicione seu TOKEN DE USUÁRIO em config.json")
    logger.warning("ATENÇÃO: Use token de USUÁRIO, não bot token!")
    logger.info("Para obter seu token: https://www.youtube.com/watch?v=YEgFvgg7ZPI")
    sys.exit(0)

token = config_values.get("token")
if not token or token == "SEU_TOKEN_DE_USUARIO_AQUI":
    logger.error("Token não configurado! Edite config.json")
    sys.exit(1)

prefix = config_values.get("prefix", "!clone")
clone_settings = config_values.get("clone_settings", {})

# ============================================================================
# BOT SETUP (SELFBOT)
# ============================================================================

# SELFBOT usa self_bot=True
bot = commands.Bot(
    command_prefix=prefix,
    case_insensitive=True,
    self_bot=True,  # IMPORTANTE: True para selfbot
    help_command=None
)


# ============================================================================
# FUNÇÕES DE CLONAGEM
# ============================================================================

class ServerCloner:
    """Classe de clonagem."""
    
    def __init__(self, bot: commands.Bot, settings: dict):
        self.bot = bot
        self.settings = settings
        self.role_map: Dict[int, discord.Role] = {}
        self.category_map: Dict[int, discord.CategoryChannel] = {}
        self.channel_map: Dict[int, discord.abc.GuildChannel] = {}
        self.emoji_map: Dict[int, discord.Emoji] = {}
        self.webhook_map: Dict[int, discord.Webhook] = {}
    
    async def retry_with_backoff(self, func, *args, retries: int = 5, base_delay: float = 1.0, **kwargs):
        """Executa com retry."""
        for attempt in range(retries):
            try:
                return await func(*args, **kwargs)
            except discord.HTTPException as e:
                if attempt == retries - 1:
                    raise
                wait = base_delay * (2 ** attempt)
                logger.warning(f"Rate limit. Aguardando {wait:.1f}s...")
                await asyncio.sleep(wait)
            except Exception as e:
                logger.error(f"Erro: {e}")
                raise
    
    async def clear_guild(self, guild: discord.Guild):
        """Limpa servidor."""
        logger.info(f"Limpando servidor: {guild.name}")
        
        # Deleta canais
        for channel in guild.channels:
            try:
                await self.retry_with_backoff(channel.delete)
                logger.debug(f"Canal deletado: {channel.name}")
                await asyncio.sleep(0.3)
            except Exception as e:
                logger.error(f"Erro ao deletar canal {channel.name}: {e}")
        
        # Deleta roles (exceto @everyone e managed)
        for role in guild.roles:
            if role.is_default() or role.managed or role.position >= guild.me.top_role.position:
                continue
            try:
                await self.retry_with_backoff(role.delete)
                logger.debug(f"Role deletado: {role.name}")
                await asyncio.sleep(0.3)
            except Exception as e:
                logger.error(f"Erro ao deletar role {role.name}: {e}")
        
        # Deleta emojis
        for emoji in guild.emojis:
            try:
                await self.retry_with_backoff(emoji.delete)
                logger.debug(f"Emoji deletado: {emoji.name}")
                await asyncio.sleep(0.3)
            except Exception as e:
                logger.error(f"Erro ao deletar emoji {emoji.name}: {e}")
        
        logger.success("Servidor limpo!")
        await asyncio.sleep(2)
    
    async def clone_guild_settings(self, source: discord.Guild, target: discord.Guild):
        """Clona configurações."""
        if not self.settings.get("guild_settings"):
            return
        
        logger.info("Clonando configurações...")
        
        try:
            kwargs = {}
            
            # Nome
            name = self.settings.get("name_syntax", "%original%-copy").replace("%original%", source.name)
            kwargs["name"] = name
            
            # Ícone
            if self.settings.get("icon") and source.icon:
                try:
                    icon_bytes = await source.icon.read()
                    kwargs["icon"] = icon_bytes
                except Exception as e:
                    logger.warning(f"Erro ao copiar ícone: {e}")
            
            # Banner
            if self.settings.get("banner") and source.banner:
                try:
                    banner_bytes = await source.banner.read()
                    kwargs["banner"] = banner_bytes
                except Exception as e:
                    logger.warning(f"Erro ao copiar banner: {e}")
            
            if kwargs:
                await self.retry_with_backoff(target.edit, **kwargs)
                logger.success("Configurações copiadas!")
            
            await asyncio.sleep(self.settings.get("clone_delay", 0.5))
        
        except Exception as e:
            logger.error(f"Erro ao clonar configurações: {e}")
    
    async def clone_roles(self, source: discord.Guild, target: discord.Guild):
        """Clona roles."""
        if not self.settings.get("roles"):
            return
        
        logger.info("Clonando roles...")
        
        self.role_map[source.default_role.id] = target.default_role
        
        roles = [r for r in source.roles if not r.is_default() and not r.managed]
        roles_sorted = sorted(roles, key=lambda r: r.position)
        
        created_roles = []
        
        for role in roles_sorted:
            try:
                new_role = await self.retry_with_backoff(
                    target.create_role,
                    name=role.name,
                    permissions=role.permissions,
                    colour=role.colour,
                    hoist=role.hoist,
                    mentionable=role.mentionable,
                    reason=f"Clonado de {source.name}"
                )
                self.role_map[role.id] = new_role
                created_roles.append((role, new_role))
                logger.success(f"Role: {role.name}")
                await asyncio.sleep(self.settings.get("clone_delay", 0.5))
            except Exception as e:
                logger.error(f"Erro role {role.name}: {e}")
        
        # Ajusta posições
        try:
            positions = [
                {"id": new_role.id, "position": orig_role.position}
                for orig_role, new_role in created_roles
            ]
            if positions:
                await self.retry_with_backoff(target.edit_role_positions, positions=positions)
                logger.success("Posições ajustadas!")
        except Exception as e:
            logger.warning(f"Erro posições: {e}")
    
    async def clone_categories(self, source: discord.Guild, target: discord.Guild):
        """Clona categorias."""
        if not self.settings.get("categories"):
            return
        
        logger.info("Clonando categorias...")
        
        categories = sorted(source.categories, key=lambda c: c.position)
        
        for category in categories:
            try:
                overwrites = {}
                if self.settings.get("overwrites"):
                    for target_obj, perm in category.overwrites.items():
                        if isinstance(target_obj, discord.Role):
                            new_role = self.role_map.get(target_obj.id)
                            if new_role:
                                overwrites[new_role] = perm
                
                new_category = await self.retry_with_backoff(
                    target.create_category,
                    name=category.name,
                    overwrites=overwrites,
                    reason=f"Clonado"
                )
                self.category_map[category.id] = new_category
                logger.success(f"Categoria: {category.name}")
                await asyncio.sleep(self.settings.get("clone_delay", 0.5))
            except Exception as e:
                logger.error(f"Erro categoria {category.name}: {e}")
    
    async def clone_channels(self, source: discord.Guild, target: discord.Guild):
        """Clona canais."""
        if not self.settings.get("channels"):
            return
        
        logger.info("Clonando canais...")
        
        def sort_key(ch):
            cat_pos = ch.category.position if ch.category else -1
            return (cat_pos, ch.position)
        
        channels = sorted(source.channels, key=sort_key)
        
        for channel in channels:
            try:
                parent = self.category_map.get(channel.category.id) if channel.category else None
                
                overwrites = {}
                if self.settings.get("overwrites"):
                    for target_obj, perm in channel.overwrites.items():
                        if isinstance(target_obj, discord.Role):
                            new_role = self.role_map.get(target_obj.id)
                            if new_role:
                                overwrites[new_role] = perm
                
                if isinstance(channel, discord.TextChannel):
                    new_channel = await self.retry_with_backoff(
                        target.create_text_channel,
                        name=channel.name,
                        topic=channel.topic,
                        nsfw=channel.nsfw,
                        slowmode_delay=channel.slowmode_delay,
                        overwrites=overwrites,
                        category=parent
                    )
                    logger.success(f"Texto: {channel.name}")
                
                elif isinstance(channel, discord.VoiceChannel):
                    new_channel = await self.retry_with_backoff(
                        target.create_voice_channel,
                        name=channel.name,
                        bitrate=min(channel.bitrate, target.bitrate_limit),
                        user_limit=channel.user_limit,
                        overwrites=overwrites,
                        category=parent
                    )
                    logger.success(f"Voz: {channel.name}")
                
                elif isinstance(channel, discord.StageChannel):
                    new_channel = await self.retry_with_backoff(
                        target.create_stage_channel,
                        name=channel.name,
                        topic=channel.topic if hasattr(channel, 'topic') else None,
                        overwrites=overwrites,
                        category=parent
                    )
                    logger.success(f"Stage: {channel.name}")
                
                else:
                    logger.warning(f"Canal desconhecido: {channel.name}")
                    continue
                
                self.channel_map[channel.id] = new_channel
                await asyncio.sleep(self.settings.get("clone_delay", 0.5))
            
            except Exception as e:
                logger.error(f"Erro canal {channel.name}: {e}")
    
    async def clone_emojis(self, source: discord.Guild, target: discord.Guild):
        """Clona emojis."""
        if not self.settings.get("emoji"):
            return
        
        logger.info("Clonando emojis...")
        
        import aiohttp
        async with aiohttp.ClientSession() as session:
            for emoji in source.emojis:
                try:
                    async with session.get(str(emoji.url)) as resp:
                        if resp.status != 200:
                            continue
                        img_bytes = await resp.read()
                    
                    allowed_roles = [
                        self.role_map[r.id]
                        for r in emoji.roles
                        if r.id in self.role_map
                    ]
                    
                    new_emoji = await self.retry_with_backoff(
                        target.create_custom_emoji,
                        name=emoji.name,
                        image=img_bytes,
                        roles=allowed_roles or None
                    )
                    self.emoji_map[emoji.id] = new_emoji
                    logger.success(f"Emoji: {emoji.name}")
                    await asyncio.sleep(self.settings.get("clone_delay", 0.5))
                except Exception as e:
                    logger.error(f"Erro emoji {emoji.name}: {e}")
    
    async def clone_webhooks(self, source: discord.Guild, target: discord.Guild):
        """Clona webhooks."""
        if not self.settings.get("webhooks"):
            return
        
        logger.info("Clonando webhooks...")
        
        try:
            webhooks = await source.webhooks()
        except Exception as e:
            logger.error(f"Erro listar webhooks: {e}")
            return
        
        for webhook in webhooks:
            try:
                target_channel = self.channel_map.get(webhook.channel_id)
                if not target_channel:
                    continue
                
                avatar_bytes = None
                if webhook.avatar:
                    try:
                        avatar_bytes = await webhook.avatar.read()
                    except:
                        pass
                
                new_webhook = await self.retry_with_backoff(
                    target_channel.create_webhook,
                    name=webhook.name,
                    avatar=avatar_bytes
                )
                self.webhook_map[webhook.id] = new_webhook
                logger.success(f"Webhook: {webhook.name}")
                await asyncio.sleep(self.settings.get("clone_delay", 0.5))
            except Exception as e:
                logger.error(f"Erro webhook {webhook.name}: {e}")
    
    async def clone_server(self, source_id: int, target_id: int):
        """Clona servidor completo."""
        source = self.bot.get_guild(source_id)
        target = self.bot.get_guild(target_id)
        
        if not source:
            logger.error(f"Servidor origem (ID: {source_id}) não encontrado!")
            return False
        
        if not target:
            logger.error(f"Servidor destino (ID: {target_id}) não encontrado!")
            return False
        
        logger.info("=" * 60)
        logger.info(f"Clonagem: {source.name} → {target.name}")
        logger.info("=" * 60)
        
        try:
            if self.settings.get("clear_guild"):
                await self.clear_guild(target)
            
            await self.clone_guild_settings(source, target)
            await self.clone_roles(source, target)
            await self.clone_categories(source, target)
            await self.clone_channels(source, target)
            await self.clone_emojis(source, target)
            await self.clone_webhooks(source, target)
            
            # Salva mapping
            mapping = {
                "source": {"id": source.id, "name": source.name},
                "target": {"id": target.id, "name": target.name},
                "timestamp": datetime.now().isoformat(),
                "roles": {str(k): v.id for k, v in self.role_map.items()},
                "categories": {str(k): v.id for k, v in self.category_map.items()},
                "channels": {str(k): v.id for k, v in self.channel_map.items()},
                "emojis": {str(k): v.id for k, v in self.emoji_map.items()},
                "webhooks": {str(k): v.id for k, v in self.webhook_map.items()},
            }
            
            with open("mapping.json", "w", encoding="utf-8") as f:
                json.dump(mapping, f, indent=4, ensure_ascii=False)
            
            logger.info("=" * 60)
            logger.success("CLONAGEM CONCLUÍDA!")
            logger.info("=" * 60)
            logger.info(f"Roles: {len(self.role_map) - 1}")
            logger.info(f"Categorias: {len(self.category_map)}")
            logger.info(f"Canais: {len(self.channel_map)}")
            logger.info(f"Emojis: {len(self.emoji_map)}")
            logger.info(f"Webhooks: {len(self.webhook_map)}")
            logger.info("=" * 60)
            return True
        
        except Exception as e:
            logger.critical(f"ERRO: {e}")
            import traceback
            traceback.print_exc()
            return False


# ============================================================================
# EVENTOS E COMANDOS
# ============================================================================

@bot.event
async def on_ready():
    """Quando o bot estiver pronto."""
    logger.success(f"Conectado como {bot.user} (ID: {bot.user.id})")
    logger.info(f"Servidores: {len(bot.guilds)}")
    logger.info(f"Prefixo: {prefix}")
    logger.warning("SELFBOT - Use por sua conta e risco!")
    logger.info(f"Digite {prefix}help para ver comandos")


@bot.event
async def on_command_error(ctx, error):
    """Tratamento de erros."""
    if isinstance(error, commands.CommandNotFound):
        return
    logger.error(f"Erro no comando: {error}")


@bot.command(name="help", aliases=["h", "ajuda"])
async def show_help(ctx):
    """Mostra ajuda."""
    help_text = f"""```
Discord Server Cloner v{VERSION}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Comandos:
  {prefix}clone <origem> <destino>
    Clona servidor
    
  {prefix}servers
    Lista servidores
    
  {prefix}config
    Mostra configuração
    
  {prefix}help
    Mostra esta mensagem

Exemplo:
  {prefix}clone 123456789 987654321
  
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```"""
    await ctx.send(help_text, delete_after=30)


@bot.command(name="servers", aliases=["guilds", "s"])
async def list_servers(ctx):
    """Lista servidores."""
    if not bot.guilds:
        await ctx.send("❌ Você não está em nenhum servidor!", delete_after=10)
        return
    
    text = "```\nServidores:\n" + "=" * 50 + "\n\n"
    for i, guild in enumerate(bot.guilds, 1):
        text += f"{i}. {guild.name}\n"
        text += f"   ID: {guild.id}\n"
        text += f"   Membros: {guild.member_count}\n\n"
    text += "```"
    
    await ctx.send(text, delete_after=60)


@bot.command(name="config", aliases=["cfg", "c"])
async def show_config(ctx):
    """Mostra config."""
    cfg_text = f"""```
Configuração:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Limpar Servidor: {clone_settings.get('clear_guild')}
Ícone: {clone_settings.get('icon')}
Banner: {clone_settings.get('banner')}
Roles: {clone_settings.get('roles')}
Categorias: {clone_settings.get('categories')}
Canais: {clone_settings.get('channels')}
Overwrites: {clone_settings.get('overwrites')}
Emojis: {clone_settings.get('emoji')}
Webhooks: {clone_settings.get('webhooks')}

Delay: {clone_settings.get('clone_delay')}s
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```"""
    await ctx.send(cfg_text, delete_after=30)


@bot.command(name="clone")
async def clone_server_command(ctx, source_id: int, target_id: int):
    """Clona servidor."""
    msg = await ctx.send(f"🔄 Iniciando...\n**Origem:** {source_id}\n**Destino:** {target_id}")
    
    try:
        cloner = ServerCloner(bot, clone_settings)
        success = await cloner.clone_server(source_id, target_id)
        
        if success:
            await msg.edit(content="✅ Clonagem concluída! Veja os logs.")
        else:
            await msg.edit(content="❌ Erro na clonagem. Veja os logs.")
    except Exception as e:
        await msg.edit(content=f"❌ Erro: {e}")
        logger.error(f"Erro: {e}")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info(f"Discord Server Cloner {VERSION}")
    logger.info("=" * 60)
    logger.info("Conectando...")
    
    try:
        bot.run(token, log_handler=None)
    except discord.LoginFailure:
        logger.error("❌ Token inválido!")
        logger.error("Use um TOKEN DE USUÁRIO, não bot token!")
        logger.error("Tutorial: https://www.youtube.com/watch?v=YEgFvgg7ZPI")
    except Exception as e:
        logger.critical(f"Erro: {e}")
        import traceback
        traceback.print_exc()
