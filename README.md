# Avito Scraper MVP

Стартовый MVP CLI-приложения для сбора объявлений Avito без официального API.

## Стек

- Python 3.11+
- Playwright
- BeautifulSoup
- SQLite

## Что собирает

- `item_id`
- `title`
- `price`
- `url`
- `location`
- `seller_name`
- `published_at`
- `description`
- `scraped_at`

## Структура

```text
app/
  collectors/
    browser.py
    avito_collector.py
  parsers/
    avito_parser.py
  storage/
    sqlite_repo.py
  models/
    dto.py
  utils/
    config.py
    logger.py
  main.py
requirements.txt
.env.example
README.md
```

## Установка

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

## Запуск

Базовый сбор:

```bash
python -m app.main "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ?cd=1" --pages 2
```

С детальным обходом карточек:

```bash
python -m app.main "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ?cd=1" --pages 2 --detailed
```

С явным путём экспорта:

```bash
python -m app.main "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ?cd=1" --pages 1 --export exports/result.csv
```

## Как работает

1. Открывает поисковую выдачу Avito в Chromium через Playwright.
2. По каждой странице выдачи парсит HTML через BeautifulSoup.
3. Извлекает карточки объявлений и нормализует поля.
4. При `--detailed` дополнительно заходит в каждое объявление и добирает описание/продавца.
5. Сохраняет данные в SQLite с upsert по `item_id`.
6. Экспортирует содержимое таблицы в CSV.

## Ограничения и риски

- Верстка Avito может меняться; CSS-селекторы в MVP могут потребовать актуализации.
- Без прокси/ротации/IP-warming возможны rate-limit, captcha или блокировки.
- `published_at`, `seller_name` и `description` особенно чувствительны к изменениям DOM.
- `item_id` извлекается из атрибутов карточки или URL; для части объявлений может потребоваться дополнительная логика.
- В текущем MVP отсутствуют ретраи, прокси, cookies-сессии, anti-bot обход и параллельный детальный сбор.

## Дальше можно усилить

- добавить retry/backoff и обработку captcha;
- сохранить raw HTML для диагностики;
- расширить схему БД историей цен;
- добавить тесты на парсер по сохранённым HTML-снапшотам.
