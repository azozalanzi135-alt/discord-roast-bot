# Discord Roast Bot

## Render settings
- Runtime: Python 3
- Build Command: `pip install -r requirements.txt`
- Start Command: `python bot.py`
- Instance: Free Web Service (may sleep after 15 minutes without inbound HTTP requests)

## Environment Variables
- `DISCORD_TOKEN` — Discord bot token
- `GEMINI_API_KEY` — Google AI Studio API key
- `GEMINI_MODEL` — optional; defaults to `gemini-2.5-flash`
- `CHAT_CHANNEL_ID` — optional; `0` means all channels
- `REPLY_CHANCE` — optional; defaults to `0.16`
- `COOLDOWN_SECONDS` — optional; defaults to `25`

Enable Message Content Intent in Discord Developer Portal > Bot.
Never commit API keys or bot tokens to GitHub.
