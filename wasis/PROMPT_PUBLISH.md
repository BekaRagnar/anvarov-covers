# WasIs: публикация в Instagram (19:30)

Публикуешь только одобренное. Нет `wasis/instagram.json` (`{"username", "instagramPageId"}`) — ничего не делай и закончи.
1. Собери ответы: запусти wasis_bot.yml (как в PROMPT_DRAFT.md, шаг 6), подожди минуту, git pull.
2. Возьми из `wasis/pending/` самый старый файл с `"approved": true` и `"published": false`. Нет такого: закончи. За один запуск ровно ОДИН пост.
3. Открой все картинки из media глазами и проверь подпись. Явная ошибка: не публикуй, сообщи Бехзоду.
4. Сначала запиши в файл `"publishing": "<время ISO>"`, commit и push. Если `publishing` уже стоял, прошлый запуск мог успеть опубликовать: проверь последние посты аккаунта (Zapier, Instagram for Business, new_media) и не публикуй второй раз.
5. Zapier, Instagram for Business, publish_media_v2: instagramPageId из instagram.json, media — ссылки `https://raw.githubusercontent.com/BekaRagnar/anvarov-covers/<SHA последнего коммита>/<путь>`, caption из файла. При ошибке перед повтором проверь, что поста нет; не больше одного повтора.
6. Запиши `"published": true`, ссылку и время, в topics.json статус `published`. Commit, push. Отчёт через SendUserMessage со ссылкой на пост.
