# Бот-отвечальщик по порталу

Вопрос в Telegram → поиск (BM25) по тексту портала → ответ Claude **только по найденным фрагментам** со ссылками на страницы и вкладки стран. Если ответа в портале нет или стоит ⏳ — бот так и говорит.

- `build_index.py` — индекс `qa-index.json` (собирается при публикации сайта, лежит на GitHub Pages; бот берёт свежий сам).
- `worker.js` — Cloudflare Worker (вебхук Telegram).
- `test_qa.mjs` — проверка поиска.
- Выкладка: workflow `deploy-qa-bot` (кнопка Run workflow), секреты репозитория:
  `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `QA_BOT_TOKEN` (токен бота), `ANTHROPIC_API_KEY`,
  `QA_WEBHOOK_SECRET` (любая случайная строка), `QA_ALLOWED_CHAT_IDS` (id чата, через запятую).
- Отдельный бот для вопросов лучше завести у @BotFather (токен ежедневного бота — только отправка).
