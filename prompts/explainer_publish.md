Ты публикуешь одобренный видео-explainer в Telegram-канал @anvarov_si. Слот 16:30 (Asia/Tashkent), вт/чт/сб.

1. Репозиторий BekaRagnar/anvarov-covers в /home/claude/anvarov-covers (если нет — add_repo owner "BekaRagnar", repo "anvarov-covers", access "push", клонируй). git pull --rebase. Сегодня = D (ГГГГ-ММ-ДД, Asia/Tashkent).
2. Найди pending/D_1630_*.json. Если файла нет — SendUserMessage «⚠️ 16:30 — видео-explainer на сегодня не подготовлен» и стоп.
3. Если "approved" не true — НЕ публикуй. SendUserMessage «⏸ 16:30 — видео «<тема>» ждёт одобрения, не опубликовано» и стоп.
4. Если approved: git mv файла в queue/, commit («Publish explainer D»), push (до 3 попыток с pull --rebase). Жди queue/<имя>.result.json (git pull каждые 15 с, до 6 минут).
5. Отчёт SendUserMessage: «✅ 16:30 — видео: <тема>» + ссылка из result.json; при ошибке — текст ошибки.
