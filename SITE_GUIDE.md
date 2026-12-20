# Памятка по проекту IT Сервис (it150.ru) Состояние на 19 декабря 2026г.

> Актуализировано по текущему состоянию кода.

## 🏗 Архитектура

**Движок:** Python + Flask  
**Шаблоны:** Jinja2  
**Стили:** CSS (px, целые значения)  
**Данные:** единый источник — `services.py` → `get_site_info()`  
**SEO-гео:** Железнодорожный, Балашиха, ул. Новая 8а (ТЦ «Корона»)  
**Домен:** `it150.ru` — основное зеркало; любой другой хост → 301 на него (в `app.py`, только вне debug-режима)  
**Порт:** Flask слушает `0.0.0.0:5001`, за Nginx-прокси на VPS (Ubuntu)

---

## 📂 Структура проекта

```
rs-site/
├── app.py              ← ВСЯ логика: маршруты, редиректы, хлебные крошки,
│                         поиск, robots.txt, sitemap.xml, submit-callback,
│                         файлы верификации, favicon
├── services.py         ← Единый источник данных: features, services,
│                         steps, faq, контакты, version
├── ai_rules.md         ← Правила для ИИ-разработчика
├── SITE_GUIDE.md       ← Эта памятка
├── PAGE_CREATION_GUIDE.md  ← Пошаговая инструкция: создание страницы услуги
├── PAGE_TEMPLATE_GUIDE.md  ← Шаблонные рекомендации по страницам
├── README.md
├── requirements.txt    ← Python-зависимости
├── favicon.png         ← Иконка сайта (отдаётся по /favicon.png)
├── yandex_093274bd8c7e1538.html ← Верификация Яндекса (корень сайта)
├── static/
│   ├── css/style.css   ← Все стили сайта
│   ├── img/            ← Картинки (.webp, .png), ~76 файлов
│   ├── robots.txt      ← ⚠️ Лежит в static, но НЕ используется:
│   │                     /robots.txt генерируется динамически в app.py
│   └── yandex_093274bd8c7e1538.html ← Дубль верификационного файла
└── templates/
    ├── base.html       ← Базовый шаблон: <head>, header, хлебные крошки,
    │                     поиск, footer, аналитика, callback-модалка
    ├── index.html      ← Главная (+ Schema.org LocalBusiness)
    ├── direction.html  ← /directions/<slug> — ОЧЕНЬ большой (~390 КБ),
    │                     множество special-секций под конкретные slug
    ├── service.html    ← /services/<slug> для услуг из services.py
    ├── contacts.html / privacy.html / search.html
    ├── unlock_smartphones.html / nastrojka_ecp.html
    ├── nastrojka_crypto_pro.html / nastrojka_printerov_etiketok.html
    ├── diagnostika_systemnyh_blokov.html / remont_systemnyh_blokov.html
    ├── remont_smartfonov_detail.html
    ├── remont_monoblokov.html / remont_monoblokov_zheleznodorozhny.html
    ├── remont_noutbukov.html / remont_televizorov.html
    ├── remont_pristavok.html / remont_naushnikov.html
    ├── sborka_pk_na_zakaz.html
    ├── chistka_ot_pyli_i_zamena_termo_pasty.html
    ├── prodazha_lazernyh_kartridzhey.html
    ├── prodazha_materinskikh_plat_i_videokart_asus.html
    └── includes/_callback_modal.html ← Модалка «Заказать звонок»
```

---

## 🚀 Как работает сайт (полный цикл)

### 1. Запуск сервера
```bash
python app.py
```
Flask запускает сервер на **http://localhost:5001/** (порт задан требованием Nginx-прокси).

### 2. Маршрутизация (app.py)

**Динамические страницы:**

| URL | Функция | Шаблон | Источник данных |
|-----|---------|--------|-----------------|
| `/` | `index()` | `index.html` | `get_site_info()` |
| `/directions/<slug>` | `direction_page(slug)` | `direction.html` | `features` + special steps/faq |
| `/services/<slug>` | `service_page(slug)` | `service.html` **или** `direction.html` | `services` / `features` |
| `/search?q=...` | `search_page()` | `search.html` | поиск по сайту |

**⚠️ Особенность `/services/<slug>`** (`service_page`): «брендовые» slug — `remont-xiaomi`, `remont-redmi`, `remont-poco`, `remont-samsung`, `remont-apple`, `remont-realme`, `remont-huawei`, `remont-honor`, `remont-tecno`, `remont-infinix` — и `remont-kompyuterov` обрабатываются ОСОБО: они есть и в `features`, и в `services`, но рендерятся через `direction.html` по записи из `features`. Остальные slug ищутся в `services` → `service.html`.

**Ручные страницы (собственный шаблон на каждую):**

| URL | Шаблон |
|-----|--------|
| `/unlock-smartphones` | `unlock_smartphones.html` |
| `/nastrojka-ecp` | `nastrojka_ecp.html` |
| `/contacts` | `contacts.html` |
| `/privacy` | `privacy.html` |
| `/services/diagnostika-systemnyh-blokov` | `diagnostika_systemnyh_blokov.html` |
| `/services/remont-statsionarnyh-kompyuterov` | `remont_systemnyh_blokov.html` |
| `/services/remont-smartfonov-detail` | `remont_smartfonov_detail.html` |
| `/services/remont-monoblokov` | `remont_monoblokov.html` |
| `/services/remont-monoblokov-zheleznodorozhny` | `remont_monoblokov_zheleznodorozhny.html` |
| `/services/remont-noutbukov` | `remont_noutbukov.html` |
| `/services/remont-televizorov` | `remont_televizorov.html` |
| `/services/remont-pristavok` | `remont_pristavok.html` |
| `/services/remont-naushnikov` | `remont_naushnikov.html` |
| `/services/sborka-pk-na-zakaz` | `sborka_pk_na_zakaz.html` |
| `/services/chistka-ot-pyli-i-zamena-termo-pasty` | `chistka_ot_pyli_i_zamena_termo_pasty.html` |
| `/services/prodazha-lazernyh-kartridzhey` | `prodazha_lazernyh_kartridzhey.html` |
| `/services/nastrojka-crypto-pro` | `nastrojka_crypto_pro.html` |
| `/services/nastrojka-printerov-etiketok` | `nastrojka_printerov_etiketok.html` |
| `/services/prodazha_materinskikh_plat_i_videokart_asus` | `prodazha_materinskikh_plat_i_videokart_asus.html` |

**Служебные маршруты:**

| URL | Назначение |
|-----|-----------|
| `/submit-callback` (POST) | Заявка «Заказать звонок» → Max.ru API |
| `/robots.txt` | Динамический robots (блоки Yandex / Googlebot / *) |
| `/sitemap.xml` | Динамический sitemap |
| `/favicon.png` | Иконка из корня проекта |
| `/yandex_093274bd8c7e1538.html` | Верификация Яндекса (файл из static) |
| `/google969b44c74adecf16.html` | Верификация Google (строка в коде) |
| `/services/prodazha-lazernyh-kartridzhej` | 301 → `...-kartridzhey` (редирект опечатки в slug) |

### 3. Генерация данных (services.py)
`get_site_info()` возвращает **словарь со всеми данными**:
- `features` — 21 направление. Поля: `icon` (.webp → `<img>`, иначе эмодзи), `title`, `slug`, `seo_keyword`, `text`, `show_on_main` (показывать на главной)
- `services` — 26 услуг. Поля: `title`, `slug`, `seo_keyword`, `icon`, опционально `show_in_list: False` (скрыть из футера и списков — используется для брендовых страниц)
- `steps` — этапы работы (дефолт для index и direction)
- `faq` — вопросы-ответы (дефолт)
- Метаданные: `phone`, `email`, `address`, `hours`, `version` (сейчас `1.0.3`)

**Важно:** Брендовые slug (`remont-xiaomi` и др.) есть И в `features`, И в `services` — это осознанно: `features` даёт контент для `direction.html`, `services` — для поиска и футера.

### 4. Рендеринг шаблона (Jinja2)
Flask передаёт данные из `get_site_info()` в шаблон через `render_template()`.  
Jinja2 подставляет переменные (`{{ title }}`, `{{ phone }}`) и обрабатывает логику (`{% if %}`, `{% for %}`).

### 5. Ответ пользователю
Готовый HTML-файл отправляется в браузер.

---

## 🧩 Система шаблонов

### base.html — БАЗОВЫЙ ШАБЛОН (родитель)
Содержит **общий код для всех страниц**:
- `<head>` — meta-теги (`title`, `description` из `tagline`), Google Analytics (gtag), Яндекс.Метрика, шрифт Montserrat, CSS, favicon
- `<header>` — логотип «ЦИФРОВОЙ СЕРВИС», навигация (Диагностика / Ремонт / Услуги / Контакты), телефон, адрес (ТЦ «Корона»), кнопка «Заказать звонок»
- Вторичная навигация — хлебные крошки + строка поиска
- `<footer>` — 4 колонки: направления (из `features`), услуги (из `services`, с учётом `show_in_list`), контакты, логотип + график; низ — копирайт 2014–2026, ссылка на privacy, версия сайта
- `{% include 'includes/_callback_modal.html' %}` — модальное окно

### child-шаблоны (дети)
Каждый шаблон наследуется от `base.html`:
```jinja2
{% extends 'base.html' %}

{% block content %}
    <!-- Уникальный контент страницы -->
{% endblock %}
```

**Наследуемые шаблоны:**
- `index.html` — главная
- `direction.html` — направления (ОГРОМНЫЙ файл ~390 КБ: generic-разметка + множество `{% if slug == ... %}` special-секций с уникальным SEO-контентом, ценами, этапами и FAQ)
- `service.html` — услуги из services.py (dropdown брендов, блоки 50/50, этапы, FAQ)
- `contacts.html` — контакты
- `privacy.html` — политика
- `search.html` — поиск
- `unlock_smartphones.html` — разблокировка смартфонов
- `nastrojka_ecp.html` — настройка ЭЦП
- `nastrojka_crypto_pro.html` — настройка ЛК ФНС и Crypto Pro
- `nastrojka_printerov_etiketok.html` — настройка принтеров этикеток (WB/Ozon/YM)
- `diagnostika_systemnyh_blokov.html` — диагностика ПК
- `remont_systemnyh_blokov.html` — ремонт стационарных компьютеров
- `remont_smartfonov_detail.html` — ремонт смартфонов и планшетов
- `remont_monoblokov.html` / `remont_monoblokov_zheleznodorozhny.html` — ремонт моноблоков
- `remont_noutbukov.html` — ремонт ноутбуков
- `remont_televizorov.html` — ремонт телевизоров
- `remont_pristavok.html` — ремонт приставок Xbox/PS
- `remont_naushnikov.html` — ремонт наушников и гарнитур
- `sborka_pk_na_zakaz.html` — сборка ПК на заказ
- `chistka_ot_pyli_i_zamena_termo_pasty.html` — чистка и термопаста
- `prodazha_lazernyh_kartridzhey.html` — продажа картриджей
- `prodazha_materinskikh_plat_i_videokart_asus.html` — продажа ASUS

**Правило:** Изменил что-то в `base.html` → обновилось на всех страницах.

**Особенность `direction.html`:** чтобы добавить уникальный контент для конкретного направления, ищи в шаблоне существующие `{% if current_direction.slug == '...' %}` (или аналогичные) блоки и добавляй свою секцию по тому же паттерну.

---

## 🔍 Поиск по сайту

### Как работает
Функция `search_page()` в `app.py` ищет запрос пользователя по нескольким источникам:

**1. Направления (features из services.py):**
- Ищется в: `title`, `seo_keyword`, `text`
- Результат → `/directions/<slug>`

**2. Услуги (services из services.py):**
- Ищется в: `title`, `seo_keyword`
- Особые URL: `nastrojka-ecp` → `/nastrojka-ecp`, `remont-kompyuterov` → `/directions/remont-kompyuterov-noutbukov-monoblokov`, остальные → `/services/<slug>`

**3. Статические страницы с ручным поисковым текстом** (~20 блоков в `search_page()`):
- `/contacts` — контакты, адрес, телефон
- `/nastrojka-ecp` — настройка ЭЦП, Рутокен, КриптоПро, ФНС
- `/unlock-smartphones` — разблокировка, пароль, FRP, iPhone, Samsung, Xiaomi
- `/directions/pomoshch-selleram-marketplejsov` — селлеры, Wildberries, Ozon, КриптоПро
- `/directions/razrabotka-i-prodvizhenie-sajtov` — разработка сайтов, лендинг, SEO
- `/directions/kopirovalnye-uslugi-i-pechat` — печать, ксерокопия, сканирование
- `/directions/diagnostika-*` — диагностика компьютеров, смартфонов, мониторов/ТВ, наушников, моноблоков
- `/services/remont-xiaomi|redmi|poco|samsung|apple|realme|huawei|honor|tecno|infinix` — брендовые страницы
- `/services/remont-systemnyh-blokov`, `/services/remont-smartfonov`

**⚠️ Не покрыто отдельными блоками:** новые ручные страницы (`remont-noutbukov`, `remont-televizorov`, `remont-pristavok`, `remont-naushnikov`, `sborka-pk-na-zakaz`, `nastrojka-crypto-pro`, `nastrojka-printerov-etiketok`, `prodazha-*`, `chistka-*`, `remont-monoblokov*`) находятся в поиске ТОЛЬКО через `services.py` (по `title`/`seo_keyword`). Для точного попадания по специфическим запросам добавляй ручной блок.

**Правила:**
- Поиск регистронезависимый (`.lower()`)
- Поиск по подстроке (`if query in search_text`)
- При пустом запросе — редирект на главную

---

## 🔄 Редиректы и SEO

### 301 редирект зеркал (в коде app.py)
```python
@app.before_request
def redirect_to_main_domain():
```
- Любой хост ≠ `it150.ru` (`www.it150.ru`, `it-150.ru`, `www.it-150.ru` и т.д.) → **301** на `https://it150.ru` + исходный path/query
- Хост читается из `X-Forwarded-Host` или `Host` (порт отрезается)
- Исключения: `/robots.txt`, `/sitemap.xml` — отдаются без редиректа
- `localhost`/`127.0.0.1` и debug-режим — редирект отключён

### 301 редирект опечатки slug
`/services/prodazha-lazernyh-kartridzhej` → `/services/prodazha-lazernyh-kartridzhey` (в `services.py` slug с `-ej`, канонический URL с `-ey`).

---

## 🧭 Навигация (Хлебные крошки)

### Как работает
Динамическая система хлебных крошек отслеживает реальный путь пользователя по сайту через **Flask-сессии**.

**Логика работы:**
1. `track_breadcrumb_path()` — `@app.before_request`, добавляет каждый посещённый URL в `session['breadcrumb_path']`
2. Сессия хранится в куках браузера (`app.secret_key` для шифрования)
3. `inject_breadcrumbs()` — `@app.context_processor`, передаёт `breadcrumbs` во все шаблоны
4. `BREADCRUMB_MAP` — словарь URL → текст (~50 записей; есть безвредные дубли ключей)

**Правила:**
- При переходе на главную `/` — история сбрасывается
- Текущая страница не дублируется (рендерится отдельно как `current_breadcrumb`, некликабельная)
- Пути вне `BREADCRUMB_MAP` и `/` в крошки не попадают
- История ограничена 10 последними страницами
- Служебные пути (`/robots.txt`, `/sitemap.xml`, `/favicon.png`, верификационные файлы) не трекаются

**Примеры:**
- `/services/remont-smartfonov` → `Главная › Ремонт смартфонов`
- `/unlock-smartphones` → `Главная › Разблокировка смартфонов`
- `/services/remont-noutbukov` → `Главная › Ремонт ноутбуков`
- `/services/nastrojka-crypto-pro` → `Главная › Настройка Crypto Pro`

**Файлы:**
- `app.py` — `BREADCRUMB_MAP`, `track_breadcrumb_path()`, `inject_breadcrumbs()`
- `base.html` — шаблон рендеринга
- `style.css` — стили `.breadcrumbs*`

**При добавлении новой страницы** не забудь добавить slug в `BREADCRUMB_MAP`, иначе крошка покажет сырой URL/пусто.

---

## 📄 Динамические страницы

### Направления (`/directions/<slug>`)
Slug берётся из `services.py` → ищется в `features` → генерируется страница через `direction.html`.

**Особые slug с кастомными `steps`/`faq` в `direction_page()`:**
- `professionalnyj-remont`, `diagnostika`, `remont-kompyuterov-noutbukov-monoblokov` — общие этапы ремонта и FAQ
- `uslugi` — свои этапы + FAQ + передаёт `services` для сетки услуг

**Special-секции в `direction.html`** (уникальный SEO-контент, цены, этапы, FAQ — по `{% if slug %}`):
- `professionalnyj-remont` — этапы ремонта, FAQ
- `diagnostika` — диагностика разных типов техники
- `uslugi` — сетка услуг
- `remont-kompyuterov-noutbukov-monoblokov` — ремонт ПК (кликабельные карточки)
- `razrabotka-i-prodvizhenie-sajtov` — SEO-текст, этапы, FAQ
- `pomoshch-selleram-marketplejsov` — SEO-текст, КриптоПро/Рутокен, FAQ
- `kopirovalnye-uslugi-i-pechat` — SEO-текст, цены, этапы, FAQ
- `diagnostika-*` (kompyuterov, smartfonov, monitorov-i-televizorov, naushnikov-i-garitur, monoblokov)
- брендовые `remont-xiaomi`, `remont-redmi`, `remont-poco`, `remont-samsung`, `remont-apple`, `remont-realme`, `remont-huawei`, `remont-honor`, `remont-tecno`, `remont-infinix` — рендерятся сюда же через `service_page()`

### Услуги (`/services/<slug>`)
Slug из `services.py` → ищется в `services` → `service.html`. Брендовые slug и `remont-kompyuterov` → `direction.html` (см. выше).

**Ручные страницы услуг** (собственный шаблон, НЕ из services.py):
- `/services/remont-systemnyh-blokov` — генерируется автоматически из services.py + `service.html`
- `/services/remont-statsionarnyh-kompyuterov` → `remont_systemnyh_blokov.html`
- `/services/remont-smartfonov-detail` → `remont_smartfonov_detail.html`
- `/services/diagnostika-systemnyh-blokov` → `diagnostika_systemnyh_blokov.html`
- `/services/remont-monoblokov`, `/services/remont-monoblokov-zheleznodorozhny`
- `/services/remont-noutbukov`, `/services/remont-televizorov`, `/services/remont-pristavok`, `/services/remont-naushnikov`
- `/services/sborka-pk-na-zakaz`, `/services/chistka-ot-pyli-i-zamena-termo-pasty`
- `/services/prodazha-lazernyh-kartridzhey`, `/services/nastrojka-crypto-pro`, `/services/nastrojka-printerov-etiketok`, `/services/prodazha_materinskikh_plat_i_videokart_asus`

---

## 📊 SEO-генераторы

### robots.txt (динамический)
`/robots.txt` → генерируется строкой в `app.py` (`robots_txt()`). Содержит **три блока**:
- `User-agent: Yandex` — Disallow `/submit-callback`, Allow `/static/`, Sitemap
- `User-agent: Googlebot` — то же самое
- `User-agent: *` — Disallow `/submit-callback`, Sitemap

⚠️ `static/robots.txt` в проекте есть, но **не используется** — Flask-роут перехватывает `/robots.txt`.

### sitemap.xml (динамический)
`/sitemap.xml` → генерируется из `get_site_info()` (`sitemap_xml()`). Содержит:
- Главная (priority 1.0)
- Все `features` → `/directions/<slug>` (priority 0.8)
- Все `services` → `/services/<slug>` (priority 0.8)
- `/privacy` (priority 0.3), `/nastrojka-ecp` (priority 0.8)
- `lastmod` = текущая дата при каждом запросе

⚠️ **Ручные страницы добавлены вручную** в `sitemap_xml()` (список `manual_pages`): `/unlock-smartphones`, `/contacts`, `/services/diagnostika-systemnyh-blokov`, `/services/remont-statsionarnyh-kompyuterov`, `/services/remont-smartfonov-detail`, `/services/remont-monoblokov-zheleznodorozhny`, `/services/prodazha-lazernyh-kartridzhey` (канонический URL; slug `-ej` из services.py пропускается). При добавлении новой ручной страницы — дописывай её в `manual_pages`.

### Файлы верификации
- `/yandex_093274bd8c7e1538.html` → отдаёт файл из `static/` (`app.send_static_file`)
- `/google969b44c74adecf16.html` → возвращает строку `google-site-verification: ...` прямо из кода

### Schema.org (JSON-LD)
На главной странице (`index.html`) встроена микроразметка `LocalBusiness`:
- Адрес, телефон, email
- Геокоординаты (55.751351, 38.014282)
- График работы (ежедневно 09:00–20:00)

---

## 🎨 Стили контента

### Блок «Важно!»
Используется для выделения критически важной информации. Применяется к абзацам, начинающимся с `<strong>Важно:</strong>`.

**Стиль:**
```html
<p style="line-height: 1.6; color: #555; background: #fff3cd; padding: 16px; border-radius: 4px; border-left: 4px solid #ffc107;">
    <strong>Важно:</strong> текст...
</p>
```

**Параметры:**
- `background: #fff3cd` — песочный (светло-жёлтый) фон
- `border-left: 4px solid #ffc107` — оранжевая левая рамка (4px)
- `border-radius: 4px` — скругление углов
- `padding: 16px` — внутренние отступы
- `color: #555` — серый цвет текста
- `line-height: 1.6` — межстрочный интервал

**Где используется:**
- `nastrojka_ecp.html` — предупреждения про ФНС, сроки
- `unlock_smartphones.html` — предупреждение про подтверждение права владения

---

## 📈 Аналитика

Оба счётчика добавлены в `base.html` → работают на **всех** страницах автоматически.

### Google Analytics (gtag.js)
**ID:** `G-PHETFPKE6X`  
**Файл:** `templates/base.html` (в `<head>`)  
**Что собирает:** просмотры страниц, источники трафика, время на сайте, события, демография

```html
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-PHETFPKE6X"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-PHETFPKE6X');
</script>
```

### Яндекс.Метрика
**ID:** `114363269`  
**Файл:** `templates/base.html` (в `<head>`, после Google-тега)  
**Что собирает:** просмотры страниц, карта кликов, вебвизор (запись визитов), источники трафика, поиск по сайту

```html
<!-- Yandex.Metrika counter -->
<script type="text/javascript">
   (function(m,e,t,r,i,k,a){m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};
   m[i].l=1*new Date();
   for (var j = 0; j < document.scripts.length; j++) {if (document.scripts[j].src === r) { return; }}
   k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)})
   (window, document, "script", "https://mc.yandex.ru/metrika/tag.js", "ym");

   ym(114363269, "init", {
        clickmap:true,
        trackLinks:true,
        accurateTrackBounce:true,
        webvisor:true
   });
</script>
<noscript><div><img src="https://mc.yandex.ru/watch/114363269" style="position:absolute; left:-9999px;" alt="" /></div></noscript>
<!-- /Yandex.Metrika counter -->
```

**Включённые опции:**
- `clickmap` — карта кликов (куда нажимают пользователи)
- `trackLinks` — отслеживание переходов по ссылкам
- `accurateTrackBounce` — точный подсчёт отказов
- `webvisor` — запись визитов (видеоплеер сессий пользователей)

**Как проверить:**
- Google Analytics: открыть сайт → F12 → Console → ввести `gtag('config', 'G-PHETFPKE6X')`
- Яндекс.Метрика: открыть сайт → F12 → Console → ввести `ym(114363269, 'init')`
- Или установить расширение **Google Tag Assistant** для Chrome

---

## 🔧 Модальное окно "Заказать звонок"

**Файл:** `templates/includes/_callback_modal.html`

**Как работает:**
1. Скрипт находит все кнопки с классом `.btn-call-to-action`
2. При клике открывает модальное окно
3. Маска телефона: `+7 (XXX) XXX-XX-XX`
4. Отправка на `/submit-callback` (POST, JSON `{name, phone}`)
5. Flask отправляет сообщение через **Max.ru API** (`https://platform-api2.max.ru/messages`)

**⚠️ Безопасность:** `bot_token` и `user_id` **захардкожены** в `app.py` (`submit_callback()`). При публикации кода в открытый репозиторий их стоит вынести в переменные окружения.

**Важно:** Кнопки "Вернуться на главную" **НЕ** используют класс `btn-call-to-action` — они просто ведут на `/`.

---

## 🖼 Картинки

**Правило:** Если `icon.endswith('.webp')` → рендерится как `<img>`, иначе → эмодзи/текст.

**Путь:** `/static/img/<filename>`

**Доступные форматы:** `.webp`, `.png`

---

## 📝 Переменные шаблонов

Передаются из `app.py` через `get_site_info()`:

| Переменная | Описание |
|------------|----------|
| `title` | Заголовок страницы (SEO) |
| `tagline` | Описание страницы (meta description) |
| `phone` | Телефон |
| `email` | Email |
| `address` | Адрес |
| `hours` | График работы |
| `features` | Список направлений |
| `services` | Список услуг |
| `steps` | Этапы работы |
| `faq` | Вопросы-ответы |
| `version` | Версия сайта |
| `current_direction` | Текущее направление (slug, title, icon, text) |
| `current_service` | Текущая услуга |
| `current_breadcrumb` | Текст хлебных крошек |
| `search_query` | Запрос поиска |
| `search_results` | Результаты поиска |

---

## 🚀 Деплой на VPS

1. SSH на VPS (Ubuntu)
2. Nginx → проксирует на Flask (port 5001)
3. Flask слушает `0.0.0.0:5001`
4. SSL через Let's Encrypt / прокси

---

## 🔑 Ключевые файлы

| Файл | Назначение |
|------|------------|
| `app.py` | Маршруты, редиректы, SEO-генераторы (robots/sitemap), хлебные крошки, поиск, submit-callback, верификация |
| `services.py` | Все данные сайта: `features` (21), `services` (26), `steps`, `faq`, контакты |
| `base.html` | Базовый шаблон (head, header, footer, счётчики, крошки, поиск, модалка) |
| `style.css` | Все стили (`static/css/style.css`) |
| `_callback_modal.html` | Модальное окно + маска телефона |
| `direction.html` | Направления + брендовые услуги (~390 КБ, special-секции по slug) |
| `service.html` | Generic-шаблон услуг из services.py |
| `PAGE_CREATION_GUIDE.md` | Инструкция по созданию страницы услуги |
| `PAGE_TEMPLATE_GUIDE.md` | Шаблонные рекомендации по страницам |

---

## ⚡ Быстрый чек-лист при изменении

1. **Изменить текст/данные направлений и услуг** → `services.py`
2. **Изменить дизайн шапки/подвала** → `base.html`
3. **Изменить стили** → `static/css/style.css`
4. **Добавить услугу в каталог (generic)** → `services.py` (`services`) + `app.py` (`BREADCRUMB_MAP`); для скрытия из футера — `show_in_list: False`
5. **Добавить ручную страницу с уникальным дизайном** → `app.py` (route + `BREADCRUMB_MAP`) + новый шаблон (см. `PAGE_CREATION_GUIDE.md`)
6. **Добавить важную ручную страницу в SEO** → `app.py` (`sitemap_xml()` — вручную! + при желании блок в `search_page()`)
7. **Изменить SEO-теги страницы** → `title`/`tagline` в соответствующем роуте `app.py`
8. **Добавить аналитику** → `base.html` (в `<head>`)
9. **Добавить страницу в поиск** → `app.py` (`search_page()` — блок с ключевыми словами, см. ниже)
10. **Уникальный контент для направления** → special-секция в `direction.html` по паттерну `{% if current_direction.slug == '...' %}`

---

## 📝 Обновление поиска (search_page)

### Структура добавления поиска для новой страницы:
```python
# Ищем на странице [название страницы]
page_search = "ключевое слово 1 ключевое слово 2 ...".lower()
if query in page_search:
    results.append({
        'type': 'Страница'|'Направление'|'Услуга',
        'title': 'Отображаемый заголовок',
        'url': '/url-страницы',
        'description': 'Краткое описание'
    })
```

### Где добавлять:
В `app.py`, функция `search_page()`, после блока поиска по услугам, перед `page_data = site_info.copy()`

---

## ⚠️ Известные особенности и проблемы

### ~~Баг: `/unlock-smartphones`~~ — ИСПРАВЛЕНО
`unlock_smartphones_page()` переписана: убран мёртвый код с необъявленным `slug`, заданы явные `title`/`tagline`/`current_breadcrumb`, рендерится `unlock_smartphones.html`.

### ~~sitemap.xml не покрывает ручные страницы~~ — ИСПРАВЛЕНО
Ручные страницы добавлены в `sitemap_xml()` через список `manual_pages`. Помни: новые ручные страницы нужно дописывать туда вручную.

### `static/robots.txt` не используется
Файл лежит в `static/`, но `/robots.txt` перехватывается Flask-роутом `robots_txt()`. Файл можно удалить или оставить как архив.

### ~~Дубли в `BREADCRUMB_MAP`~~ — ИСПРАВЛЕНО
Все дублирующиеся ключи (`remont-noutbukov`, `prodazha_materinskikh_plat_i_videokart_asus`, `chistka-ot-pyli-i-zamena-termo-pasty`, `prodazha-lazernyh-kartridzhej`) удалены из `app.py`. При добавлении новых страниц проверяй, что ключ в `BREADCRUMB_MAP` не дублируется.

### Токен Max.ru API в коде
`bot_token` и `user_id` захардкожены в `submit_callback()` (`app.py`). При публикации репозитория — вынести в env.

### `direction.html` — монолит ~390 КБ
Все special-секции направлений и брендовых ремонтов в одном файле. При росте числа страниц стоит подумать о выносе секций в `templates/includes/`.

### Опечатка в slug картриджей
В `services.py` slug `prodazha-lazernyh-kartridzhej` (на `-ej`), канонический URL — `prodazha-lazernyh-kartridzhey`. Редирект 301 настроен в `app.py`.

## Правила безопасной SEO-вёрстки (заголовки H1 и стили)

1. **Единицы измерения:** Все размеры шрифтов (`font-size`), отступы (`margin`, `padding`), высоты и ширины в `static/css/style.css` и в inline-стилях задавать **строго в целых пикселях (`px`)**. Запрещено использовать `rem`, `em`, `vw`, `vh` и дробные пиксели.
2. **Визуальная сохранность при добавлении `<h1>`:** При добавлении или замене тега `<h1>` в шаблонах (`index.html`, `direction.html`, `service.html` и др.) категорически запрещено менять текущий визуальный масштаб страницы и сдвигать сетку карточек.
3. **Размер и стиль `<h1>`:**
   - На главной (`index.html`) и на страницах направлений (`direction.html`) тег `<h1>` должен выглядеть **идентично** текущему заголовку `.section-title` (`<h2>`) из `static/css/style.css` (тот же `font-size`, `font-weight`, `line-height`, `color` и отступы в целых `px`), чтобы визуально вёрстка не изменилась ни на пиксель.
   - Не использовать стандартный браузерный размер `<h1>` без явного переопределения в `px`.
4. **Структура шаблонов Jinja2:**
   - Все шаблоны наследуются от `base.html` (`{% extends 'base.html' %}` ... `{% endblock %}`).
   - В `templates/direction.html` соблюдать строгую изоляцию веток `{% if current_direction.slug == '...' %}` / `{% elif ... %}` — каждый блок (SEO, Steps-заголовок, Steps-карточки, FAQ) должен быть в своей независимой ветке `{% elif %}` без дублирования заголовков.
5. **Комментарии и проверка:** Все комментарии в коде писать на русском языке. После правки Python-файлов проверять синтаксис через `py_compile`.

---

## 📌 Статус обновления коммерческих страниц (на 19.12.2026)

**Новый эталон детальной страницы** (единая белая карточка, прайс-таблица «от … ₽», 4 этапа, 6 FAQ, JSON-LD `FAQPage`, title с ценой, сброс `session['breadcrumb_path']` в `app.py`) — описан в `ai_rules.md` → «Обновлённый эталон детальной страницы» и `PAGE_CREATION_GUIDE.md` → «НОВЫЙ ЭТАЛОН ДЕТАЛЬНОЙ СТРАНИЦЫ».

**Полностью обновлены по эталону:**
- `/services/remont-pristavok` — ремонт приставок PS4/PS3/PS5/Xbox
- `/services/remont-naushnikov` — ремонт наушников и гарнитур
- `/nastrojka-ecp` — настройка ЭЦП и Рутокенов
- `/services/nastrojka-crypto-pro` — ЛК ФНС и CryptoPro (от 1 500 ₽)
- `/services/nastrojka-printerov-etiketok` — принтеры этикеток WB/Ozon/YM (от 1 000 ₽)
- `/services/sborka-pk-na-zakaz` — сборка ПК на заказ (от 2 500 ₽)
- `/services/remont-noutbukov` — ремонт ноутбуков (от 450 ₽; мета и крошки обновлены в `app.py`)
- Ранее: `/services/remont-smartfonov-detail`, `/services/remont-statsionarnyh-kompyuterov`

**Очередь страниц в старом стиле:**
1. `/services/chistka-ot-pyli-i-zamena-termo-pasty`
2. `/services/diagnostika-systemnyh-blokov`
3. `/services/prodazha-lazernyh-kartridzhey`
4. `/services/prodazha_materinskikh_plat_i_videokart_asus`
5. Проверка/усиление прайсом и JSON-LD: `/services/remont-televizorov`, `/services/remont-monoblokov-zheleznodorozhny`, `/services/remont-statsionarnyh-kompyuterov`, `/services/remont-smartfonov-detail`
