# MEMORY.md

- Леонид предпочитает деловой стиль общения.
- Для Python-задач используются роли `py_clow` (реализация кода) и `py_clow_rewiever` (тесты/ревью). Это важно сохранять между сессиями.
- Beelink используется как удалённая нода для SSH executor / sandbox / smoke-тестов OpenClaw. Текущий доступ подтверждён: `r3d@100.73.149.100` по ключу `~/.ssh/id_ed25519_beelink`.
- В рабочем каталоге есть Avito scraper MVP. Исторический smoke-прогон сохранил anti-bot страницу Avito (`data/smoke_page.html`), пустую smoke SQLite-базу и пустой CSV, что указывает на captcha / rate-limit / block по IP, а не на поломку слоя хранения.
- Для этого scraper добавлены безопасные anti-bot mitigation/diagnostics меры: детект captcha/rate-limit/block, сохранение raw HTML dump и screenshot, навигационный jitter, cooldown/backoff по хосту, уважение `robots.txt`, persistent storage state и отдельная интерпретация smoke-результатов.
- На Beelink удалось: установить `python3.12-venv`, поднять `.venv`, установить Python-зависимости проекта, Playwright runtime и недостающие системные библиотеки Chromium.
- Повторный реальный smoke-прогон на Beelink после safe-улучшений всё равно подтвердил проблему на уровне Avito/IP: scraper получил `HTTP 429`, сохранил debug HTML, и dump содержит `Доступ ограничен: проблема с IP`. Значит текущий blocker — anti-bot / rate-limit / IP reputation Avito на удалённой ноде, а не кодовая проблема запуска.
- Важный рабочий принцип: значимые результаты тестов и расследований нужно сразу записывать в `memory/YYYY-MM-DD.md` и, если это долгоживущий контекст, в `MEMORY.md`, чтобы не терять состояние между сессиями.
