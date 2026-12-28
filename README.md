# Сообщение доставлено в 2027

## Переменные Render
- BOT_TOKEN — токен Telegram-бота из BotFather (секрет)
- WEBHOOK_SECRET — случайная строка; можно сгенерировать в Render
- DATABASE_URL — PostgreSQL connection string

## Файлы
В корне должны быть bot.py, requirements.txt и template.png (согласованный шаблон с четырьмя плашками).

## Настройка после деплоя
1. Установить webhook: POST https://api.telegram.org/bot<TOKEN>/setWebhook, JSON {"url":"https://<service>.onrender.com/telegram","secret_token":"<WEBHOOK_SECRET>"}.
2. Ежедневно вызвать POST https://<service>.onrender.com/cron/28, затем /29, /30 и /31 в 13:00 МСК; заголовок X-Cron-Secret: <WEBHOOK_SECRET>.
3. Проверка: GET /health.

Важно: бесплатный Render засыпает при простое. Cron-вызов разбудит сервис, но доставка может задержаться. Бесплатный тариф не гарантирует точное время рассылки. PostgreSQL должен быть внешним и постоянным; локальная файловая БД не используется.
