# WasIs: слайдеры «было и сейчас»

Отдельный проект, с каналом Anvarov не смешивать. Папка `wasis/`, формат 1080×1350, язык русский.
Стиль: кобальт #2446FF, почти чёрный #090B14, белый и серебристый; шрифты Unbounded и Golos Text; настоящие фото, вырезанные из фона.

## Фото (Wikimedia Commons, workflow wasis_photos.yml)
1. `wasis/photoq/<имя>.json` `{"query": "Nokia 3310"}`, push, подождать `<имя>.result.json` (обычно 1–3 мин): придёт лист `<имя>.jpg` с номерами и списком.
2. `{"title": "File:…", "out": "wasis/photos/<имя>.jpg", "width": 1920}`, push: придёт само фото, автор и лицензия.
3. Вырезать: в /home/claude/bg `npm i @imgly/background-removal-node`, скопировать туда `wasis/tools/cut.mjs`, `node cut.mjs in.jpg out.png`.
4. Цвет: `python3 wasis/tools/grade.py out.png wasis/decks/<slug>/img/x.webp [--mode warm|bw|color] [--hide x1,y1,x2,y2,x3,y3,x4,y4]`. Номера машин закрывать через `--hide` (координаты пикселей вырезанного файла).

## Слайды
`python3 wasis/tools/render.py wasis/decks/<ГГГГ-ММ-ДД>_<slug>/deck.json` пишет 01.jpg… и sheet.jpg. Пример: `wasis/decks/2026-12-18_avtomarki/deck.json`.
Фото и заголовки подгоняются сами; если текст не помещается, скрипт завершится с ошибкой и назовёт слайд: сократить текст.

| type | поля |
|---|---|
| cover | title, img, credit |
| thennow | name, theme 0–5, then {year, title, text, img или photo (фото на весь фон)}, now {label?, title, text, img}, credit |
| change | was {label?, title, text, img}, now {label?, text, note}, credit |
| points | title, items (до 5), note, img, credit |
| number | title, value, text, note, img, credit |
| final | title, cta, img, sources |

Слайдов 5–8, первый cover, последний final. Пути img считаются от папки deck.json.
