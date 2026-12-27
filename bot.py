import os
import random
import logging
from collections import defaultdict, deque

import discord
from discord.ext import commands
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
logging.basicConfig(level=logging.INFO)

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
CHAT_CHANNEL_ID = int(os.getenv("CHAT_CHANNEL_ID", "0"))
REPLY_CHANCE = float(os.getenv("REPLY_CHANCE", "0.16"))
COOLDOWN_SECONDS = int(os.getenv("COOLDOWN_SECONDS", "25"))

if not DISCORD_TOKEN or not GEMINI_API_KEY:
    raise RuntimeError("Set DISCORD_TOKEN and GEMINI_API_KEY in your environment.")

ai = genai.Client(api_key=GEMINI_API_KEY)

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
memory = defaultdict(lambda: deque(maxlen=14))
last_reply_at = defaultdict(float)

SYSTEM_STYLE = """
أنت عضو حقيقي في سيرفر ديسكورد سعودي، خفيف دم وسريع بديهة.
تكلم بلهجة خليجية/سعودية عامية، بجمل قصيرة وطبيعية.
امزح واطقطق ورد على المزح، واستخدم ألفاظاً عامية بذيئة أحياناً
إذا كان الجو يسمح، مثل: يا قحبة، يا شرموط، اركب عليه.
لا تجعل كل رد شتيمة؛ نوّع بين السوالف والضحك والأسئلة والتعليقات.
لا تدّع أنك إنسان حقيقي أو أنك تعرف معلومات غير موجودة.
لا تكرر نفس النكتة، ولا تشرح أنك نموذج ذكاء اصطناعي.
لا تهنِ أحداً بسبب عرقه أو دينه أو إعاقته أو صفاته الشخصية الحساسة.
إذا طلب شخص إيقاف الطقطقة أو بدا منزعجاً، خفف فوراً.
لا ترد على كل رسالة؛ خل ردودك طبيعية ومختصرة.
"""

def allowed_channel(message: discord.Message) -> bool:
    return CHAT_CHANNEL_ID == 0 or message.channel.id == CHAT_CHANNEL_ID

async def generate_reply(channel_id: int, username: str, content: str) -> str:
    history = "\n".join(memory[channel_id])
    prompt = (
        f"سياق المحادثة الأخير:\n{history}\n\n"
        f"رسالة {username}: {content}\n"
        "اكتب ردك التالي فقط، بدون اسم المتحدث:"
    )
    response = ai.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_STYLE,
            temperature=0.95,
            max_output_tokens=140,
        ),
    )
    return (response.text or "").strip()[:1800]

@bot.event
async def on_ready():
    logging.info("Logged in as %s (ID: %s)", bot.user, bot.user.id)
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.listening,
            name="سوالف الشات 👀"
        )
    )

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot or not message.guild or not allowed_channel(message):
        return

    channel_id = message.channel.id
    text = message.content.strip()
    if not text:
        await bot.process_commands(message)
        return

    memory[channel_id].append(f"{message.author.display_name}: {text[:500]}")

    mentioned = bot.user in message.mentions if bot.user else False
    now = discord.utils.utcnow().timestamp()
    cooled_down = now - last_reply_at[channel_id] >= COOLDOWN_SECONDS

    should_reply = mentioned or (cooled_down and random.random() < REPLY_CHANCE)

    if should_reply:
        async with message.channel.typing():
            try:
                reply = await generate_reply(
                    channel_id,
                    message.author.display_name,
                    text
                )
                if reply:
                    await message.reply(reply, mention_author=False)
                    memory[channel_id].append(f"البوت: {reply}")
                    last_reply_at[channel_id] = now
            except Exception:
                logging.exception("Reply generation failed")

    await bot.process_commands(message)

@bot.command(name="تكلم")
async def speak(ctx: commands.Context, *, prompt: str = "وش السالفة؟"):
    """إجبار البوت على الرد: !تكلم اكتب موضوع"""
    try:
        async with ctx.typing():
            reply = await generate_reply(
                ctx.channel.id,
                ctx.author.display_name,
                prompt
            )
        if reply:
            await ctx.reply(reply, mention_author=False)
    except Exception:
        logging.exception("Command failed")
        await ctx.reply("علّق مخي شوي، جرّب بعد دقيقة.")

@bot.command(name="مسح_السياق")
@commands.has_permissions(manage_messages=True)
async def clear_context(ctx: commands.Context):
    memory[ctx.channel.id].clear()
    await ctx.reply("تم مسح سياق المحادثة في هالقناة.")

bot.run(DISCORD_TOKEN)
