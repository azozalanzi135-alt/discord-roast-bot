# بوت ديسكورد السوالف

## المتطلبات
- Python 3.10+
- Discord Bot Token
- Gemini API key

## التشغيل محلياً
1. انسخ `.env.example` إلى `.env`.
2. ضع التوكن والمفتاح في `.env`.
3. ثبّت الحزم: `pip install -r requirements.txt`
4. شغّل: `python bot.py`

## إعداد Discord Developer Portal
1. أنشئ Application ثم Bot.
2. من Bot فعّل **Message Content Intent**.
3. انسخ Bot Token وضعه في `DISCORD_TOKEN`.
4. من OAuth2 > URL Generator اختر `bot` و `Send Messages`, `Read Message History`.
5. افتح رابط الدعوة وأضف البوت إلى سيرفرك.

## السلوك
- يرد على منشن البوت دائماً.
- يرد عفوياً باحتمال مضبوط في `REPLY_CHANCE`.
- يحتفظ بآخر 14 رسالة في كل قناة أثناء عمله.
- `!تكلم موضوع` يجبره على الرد.
- `!مسح_السياق` يمسح سياق القناة للمشرفين.

لا تضع `.env` أو التوكن في GitHub. إذا انكشف التوكن، أعد ضبطه من Discord Developer Portal.
