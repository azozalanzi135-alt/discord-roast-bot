import os
import random
import asyncio
from collections import defaultdict, deque

import discord
from discord.ext import commands
from aiohttp import web
from google import genai

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
CHAT_CHANNEL_ID = int(os.getenv("CHAT_CHANNEL_ID", "0") or "0")
REPLY_CHANCE = float(os.getenv("REPLY_CHANCE", "0.16"))
COOLDOWN_SECONDS = int(os.getenv("COOLDOWN_SECONDS", "25"))
PORT = int(os.getenv("PORT", "10000"))

if not DISCORD_TOKEN or not GEMINI_API_KEY:
    raise RuntimeError("Set DISCORD_TOKEN and GEMINI_API_KEY in Render Environment Variables.")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

gemini = genai.Client(api_key=GEMINI_API_KEY)
history = defaultdict(lambda: deque(maxlen=14))
last_reply = defaultdict(float)

SYSTEM_PROMPT = """
أنت بوت ديسكورد سعودي، سوالفك عفوية وخفيفة وذكية.
تكلم بلهجة خليجية/سعودية طبيعية وباختصار.
طقطق على الأعضاء بمزح خفيف إذا جو المحادثة يسمح، وقد تستخدم ألفاظ عامية بذيئة بشكل عابر وغير جارح.
لا تهدد أحد، ولا تستهدف الأهل أو الصفات الشخصية الحساسة، ولا تحول كل رد إلى شتيمة.
جاوب على السؤال إذا كان فيه سؤال، ولا تدّعي أنك إنسان حقيقي.
"""

async def health(request):
    return web.Response(text="Discord bot is running.")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"Health server listening on port {PORT}")
    return runner

async def ask_gemini(channel_id, username, message):
    recent = "\n".join(history[channel_id])
    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"سياق المحادثة الأخير:\n{recent}\n\n"
        f"العضو {username} يقول: {message}\n"
        "اكتب ردًا مناسبًا للشات، قصيرًا وطبيعيًا."
    )
    response = await asyncio.to_thread(
        gemini.models.generate_content,
        model=GEMINI_MODEL,
        contents=prompt
    )
    return (response.text or "").strip()

async def make_reply(message, text):
    channel_id = message.channel.id
    history[channel_id].append(f"{message.author.display_name}: {text}")
    try:
        answer = await ask_gemini(channel_id, message.author.display_name, text)
        if answer:
            history[channel_id].append(f"البوت: {answer}")
            await message.reply(answer[:1900], mention_author=False)
    except Exception as exc:
        print(f"Gemini error: {exc}")

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.listening, name="سوالف الشات 👀"
    ))

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    if CHAT_CHANNEL_ID and message.channel.id != CHAT_CHANNEL_ID:
        await bot.process_commands(message)
        return

    mentioned = bot.user in message.mentions if bot.user else False
    forced = message.content.startswith("!تكلم ")
    now = asyncio.get_running_loop().time()
    allowed = (now - last_reply[message.channel.id]) >= COOLDOWN_SECONDS

    if mentioned or forced or (allowed and random.random() < REPLY_CHANCE):
        content = message.content
        if bot.user:
            content = content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "")
        if forced:
            content = content[len("!تكلم "):]
        if content.strip():
            last_reply[message.channel.id] = now
            await make_reply(message, content.strip())

    await bot.process_commands(message)

@bot.command(name="مسح_السياق")
@commands.has_permissions(manage_messages=True)
async def clear_context(ctx):
    history[ctx.channel.id].clear()
    await ctx.reply("تم مسح سياق السوالف 🧹")

async def main():
    runner = await start_web_server()
    try:
        async with bot:
            await bot.start(DISCORD_TOKEN)
    finally:
        await runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
