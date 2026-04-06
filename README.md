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

## Быстрый старт

### 1. Создать и активировать виртуальное окружение

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

Если `python3.11` недоступен, используйте установленный Python 3.11+:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Установить Python-зависимости

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Установить браузер для Playwright

```bash
playwright install chromium
```

### 4. Подготовить локальную конфигурацию

```bash
cp .env.example .env
```

### 5. Проверить CLI

Команда справки не требует установленного collector-слоя или Playwright runtime:

```bash
python3 -m app.main --help
```

## Запуск

### Базовый сбор

```bash
python3 -m app.main "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ?cd=1" --pages 2
```

### С детальным обходом карточек

```bash
python3 -m app.main "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ?cd=1" --pages 2 --detailed
```

### С явным путём экспорта

```bash
python3 -m app.main "https://www.avito.ru/moskva/kvartiry/prodam-ASgBAgICAUSSA8YQ?cd=1" --pages 1 --export exports/result.csv
```

## Полезные замечания по CLI

- `--pages` должен быть целым числом `>= 1`, иначе CLI завершится с понятной ошибкой.
- Если runtime-зависимости ещё не установлены, приложение подскажет команду для установки.
- Путь экспорта по умолчанию: `exports/avito_export_<timestamp>.csv`.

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
- Приложение теперь умеет распознавать типовые captcha/rate-limit/block страницы и складывать raw HTML в `data/debug_html/` для диагностики.

## Дальше можно усилить

- добавить retry/backoff, cookie/session reuse и более строгую классификацию anti-bot страниц;
- сохранить raw HTML для диагностики;
- расширить схему БД историей цен;
- добавить тесты на парсер по сохранённым HTML-снапшотам.
