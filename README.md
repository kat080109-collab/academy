# Сообщение доставлено в 2027

## Required file
Upload the approved image from the project owner as `template.jpg` into the repository root. The bot uses its four answer panels.

## Free services
- Render Free Web Service: Python Flask app. Free services sleep after 15 minutes without traffic and can take about a minute to wake.
- Supabase Free PostgreSQL: 500 MB. Low-activity projects may pause after 7 days; GitHub Actions calls /keepalive daily to reduce this risk, but it is not a guarantee.
- GitHub Actions: daily scheduled workflow at 13:00 Moscow time (10:00 UTC).

## Required Render environment variables
- BOT_TOKEN: token from BotFather (keep secret)
- WEBHOOK_SECRET: generate a long random secret in Render
- DATABASE_URL: Supabase PostgreSQL connection string

## Required GitHub Actions repository secrets
- SERVICE_URL: Render service base URL, e.g. https://your-service.onrender.com
- WEBHOOK_SECRET: same value as Render

## Telegram webhook
After Render deploys, set Telegram webhook using the Bot API with URL https://<service>.onrender.com/telegram and secret_token equal to WEBHOOK_SECRET. Never commit BOT_TOKEN or database credentials.

Free-tier services have no uptime or exact delivery guarantee. Render may cold-start; scheduled workflow retries requests.
