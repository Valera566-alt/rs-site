import os
import requests
from datetime import datetime, date
from typing import Dict, Any, Optional
from flask import Flask, render_template, abort, request, jsonify, redirect, send_from_directory, session, g
from services import get_site_info
from qa_data import QA_ITEMS, QA_DEVICE_TYPES, QA_CATEGORIES


app = Flask(__name__)
app.secret_key = 'it150-secret-key-change-in-production'

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

# Ключ IndexNow (32 hex-символа) для мгновенной индексации в Яндексе.
# Файл проверки доступен по адресу https://it150.ru/<INDEXNOW_KEY>.txt
INDEXNOW_KEY = '9f8e7d6c5b4a39281706f5e4d3c2b1a0'



@app.before_request
def redirect_to_main_domain():
    """SEO-склейка зеркал: безопасный редирект 301 на главное окно it150.ru (без www)"""
    if app.debug:
        return None

    # ИСКЛЮЧЕНИЕ: отдаем robots.txt и sitemap.xml сразу, игнорируя редиректы хостов
    if request.path in ['/robots.txt', '/sitemap.xml']:
        return None

    # Читаем оригинальный хост, который Nginx перенаправил во Flask
    real_host = request.headers.get('X-Forwarded-Host') or request.headers.get('Host', '')

    # Убираем порт, если он прикрепился (например, :5001)
    if real_host:
        real_host = real_host.split(':')[0]

    # Если запрос внутренний или пустой, не трогаем его
    if not real_host or real_host in ['127.0.0.1', 'localhost']:
        return None

    # Если пользователь или робот зашли с www.it150.ru, it-150.ru или www.it-150.ru
    if real_host != 'it150.ru':
        # Жестко склеиваем на главное рабочее зеркало без www
        main_url = f"https://it150.ru{request.path}"
        if request.query_string:
            main_url += f"?{request.query_string.decode('utf-8')}"
        return redirect(main_url, code=301)

    return None

# Slug'и, которые канонически обслуживаются через /services/<slug> (или отдельный роут).
# Для них /directions/<slug> отдаёт 301 на канонический URL, чтобы не было дублей контента.
DIRECTION_TO_SERVICE_REDIRECTS = {
    'remont-kompyuterov',
    'remont-xiaomi', 'remont-redmi', 'remont-poco', 'remont-samsung', 'remont-apple',
    'remont-realme', 'remont-huawei', 'remont-honor', 'remont-tecno', 'remont-infinix',
}

# Словарь slug -> breadcrumb text для хлебных крошек
BREADCRUMB_MAP = {
    '/': 'Главная',
    '/directions/professionalnyj-remont': 'Профессиональный ремонт',
    '/directions/remont-kompyuterov-noutbukov-monoblokov': 'Ремонт компьютеров, ноутбуков, моноблоков',
    '/directions/diagnostika': 'Диагностика',
    '/directions/uslugi': 'Услуги',
    '/directions/razrabotka-i-prodvizhenie-sajtov': 'Разработка и продвижение сайтов',
    '/directions/pomoshch-selleram-marketplejsov': 'Помощь селлерам маркетплейсов',
    '/directions/kopirovalnye-uslugi-i-pechat': 'Копировальные услуги и распечатка',
    '/directions/diagnostika-kompyuterov': 'Диагностика компьютеров',
    '/directions/diagnostika-smartfonov': 'Диагностика смартфонов',
    '/directions/diagnostika-monitorov-i-televizorov': 'Диагностика мониторов и телевизоров',
    '/directions/diagnostika-naushnikov-i-garitur': 'Диагностика наушников и гарнитур',
    '/directions/diagnostika-monoblokov': 'Диагностика моноблоков',
    '/directions/ustanovka-i-nastroyka-python-vscode-goland': 'Установка и настройка Python, VS Code, PyCharm, GoLand',
    '/services/remont-smartfonov': 'Ремонт смартфонов',
    '/services/remont-xiaomi': 'Ремонт Xiaomi',
    '/services/remont-redmi': 'Ремонт Redmi',
    '/services/remont-poco': 'Ремонт POCO',
    '/services/remont-samsung': 'Ремонт Samsung',
    '/services/remont-apple': 'Ремонт Apple',
    '/services/remont-realme': 'Ремонт Realme',
    '/services/remont-huawei': 'Ремонт Huawei',
    '/services/remont-honor': 'Ремонт Honor',
    '/services/remont-tecno': 'Ремонт Tecno',
    '/services/remont-infinix': 'Ремонт Infinix',
    '/services/remont-monoblokov': 'Ремонт моноблоков',
    '/services/remont-monoblokov-zheleznodorozhny': 'Ремонт моноблоков в Железнодорожном',
    '/services/remont-televizorov': 'Ремонт мониторов и телевизоров',
    '/services/remont-noutbukov': 'Ремонт ноутбуков',
    '/services/remont-systemnyh-blokov': 'Ремонт системных блоков',
    '/services/diagnostika-systemnyh-blokov': 'Диагностика системных блоков',
    '/services/remont-statsionarnyh-kompyuterov': 'Ремонт стационарных компьютеров',
    '/services/remont-kompyuterov': 'Ремонт компьютеров',
    '/services/remont-pristavok': 'Ремонт приставок',
    '/services/remont-naushnikov': 'Ремонт наушников и гарнитур',
    '/services/nastrojka-ecp': 'Настройка ЭЦП',
    '/services/nastrojka-crypto-pro': 'Настройка Crypto Pro',
    '/services/nastrojka-printerov-etiketok': 'Настройка принтеров этикеток',
    '/services/sborka-pk-na-zakaz': 'Сборка ПК на заказ',
    '/services/prodazha_materinskikh_plat_i_videokart_asus': 'Продажа видеокарт ASUS',
    '/services/chistka-ot-pyli-i-zamena-termo-pasty': 'Чистка от пыли и замена термопасты',
    '/services/prodazha-lazernyh-kartridzhey': 'Продажа лазерных картриджей',
    '/services/prodazha-i-skupka-bu-kompyuterov': 'Продажа и скупка Б/У ПК',
    '/unlock-smartphones': 'Разблокировка смартфонов',
    '/contacts': 'Контакты',
    '/privacy': 'Политика конфиденциальности',
    '/nastrojka-ecp': 'Настройка ЭЦП',
    '/search': 'Поиск',
    '/voprosy-masteru': 'Вопросы мастеру',
}

@app.before_request
def track_breadcrumb_path():
    """Отслеживает путь пользователя для хлебных крошек"""
    if request.path in ['/robots.txt', '/sitemap.xml', '/favicon.png', '/yandex_093274bd8c7e1538.html', '/google969b44c74adecf16.html', f'/{INDEXNOW_KEY}.txt']:
        return
    
    # Сбрасываем историю при переходе на главную
    if request.path == '/':
        if 'breadcrumb_path' not in session or session['breadcrumb_path'] != ['/']:
            session['breadcrumb_path'] = ['/']
            session.modified = True
        return
    
    if 'breadcrumb_path' not in session:
        session['breadcrumb_path'] = []
    
    # Если текущий путь уже есть в истории - не дублируем
    if session['breadcrumb_path'] and session['breadcrumb_path'][-1] == request.path:
        return
    
    # Добавляем текущий путь в историю
    session['breadcrumb_path'].append(request.path)
    session.modified = True
    
    # Ограничиваем историю 10 последними страницами
    if len(session['breadcrumb_path']) > 10:
        session['breadcrumb_path'] = session['breadcrumb_path'][-10:]
        session.modified = True

@app.before_request
def redirect_trailing_slash():
    """301-редирект с trailing slash на канонический URL без слэша на конце.
    Сохраняет query string (?...). Исключение — корень '/'."""
    if request.path != '/' and request.path.endswith('/'):
        clean_path = request.path.rstrip('/') or '/'
        clean_url = clean_path
        if request.query_string:
            clean_url += '?' + request.query_string.decode('utf-8')
        return redirect(clean_url, code=301)


@app.context_processor
def inject_breadcrumbs():
    """Передаёт хлебные крошки во все шаблоны (без дублирования текущей и без 'Главная')"""
    breadcrumbs = []
    path_history = session.get('breadcrumb_path', [])
    seen = set()
    
    for path in path_history:
        if path in BREADCRUMB_MAP and path not in seen and path != '/':
            breadcrumbs.append({
                'url': path,
                'title': BREADCRUMB_MAP[path]
            })
            seen.add(path)
    
    # Убираем текущую страницу из breadcrumbs (она будет добавлена отдельно)
    current_path = request.path
    if current_path in seen:
        breadcrumbs = [bc for bc in breadcrumbs if bc['url'] != current_path]
    
    return {'breadcrumbs': breadcrumbs,
            'service_slugs': {s['slug'] for s in get_site_info().get('services', [])}}

@app.route('/favicon.png')
def favicon():
    return send_from_directory(app.root_path, 'favicon.png', mimetype='image/png')
@app.route("/")
def index():
    # Главная страница: распаковываем все базовые данные
    site_info = get_site_info()
    site_info["current_breadcrumb"] = "Главная"

    # Свежие разборы мастера: 3 статьи из разных категорий, ротация раз в сутки
    day_idx = date.today().toordinal()
    categories = list(dict.fromkeys(qa['category'] for qa in QA_ITEMS))
    featured_qa = []
    for i in range(3):
        cat = categories[(day_idx + i) % len(categories)]
        cat_items = [qa for qa in QA_ITEMS if qa['category'] == cat]
        featured_qa.append(cat_items[(day_idx // len(categories)) % len(cat_items)])
    site_info["featured_qa"] = featured_qa

    return render_template("index.html", **site_info)


@app.route("/services/prodazha-lazernyh-kartridzhey")
def prodazha_lazernyh_kartridzhey_page():
    """Страница продажи лазерных картриджей"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Продажа лазерных картриджей в Железнодорожном на ул. Новая 8а — от 990 ₽ | IT Сервис"
    page_data["tagline"] = "Продажа оригинальных и совместимых лазерных картриджей для HP, Canon, Brother, Samsung, Kyocera, Xerox и Pantum в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Цены от 990 ₽, подбор по модели принтера, гарантия."
    page_data["current_breadcrumb"] = "Продажа лазерных картриджей"
    session["breadcrumb_path"] = ["/", "/services/prodazha-lazernyh-kartridzhey"]
    session.modified = True
    return render_template("prodazha_lazernyh_kartridzhey.html", **page_data)


@app.route("/services/prodazha-lazernyh-kartridzhej")
def prodazha_lazernyh_kartridzhej_redirect():
    """Редирект с kartridzhej на kartridzhey"""
    return redirect("/services/prodazha-lazernyh-kartridzhey", code=301)


@app.route("/services/chistka-ot-pyli-i-zamena-termo-pasty")
def chistka_ot_pyli_i_zamena_termo_pasty_page():
    """Страница чистки от пыли и замены термопасты"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Чистка ноутбуков и компьютеров от пыли и замена термопасты в Железнодорожном (Балашиха) — от 2 500 ₽ | IT Сервис"
    page_data["tagline"] = "Профессиональная чистка ноутбуков, системных блоков, моноблоков и видеокарт от пыли с заменой термопасты и термопрокладок в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Замер температур до и после, гарантия на работы."
    page_data["current_breadcrumb"] = "Чистка от пыли и замена термопасты"
    # Фиксированная цепочка крошек: Главная → Чистка от пыли и замена термопасты
    session['breadcrumb_path'] = ['/', '/services/chistka-ot-pyli-i-zamena-termo-pasty']
    session.modified = True
    return render_template("chistka_ot_pyli_i_zamena_termo_pasty.html", **page_data)


@app.route("/services/sborka-pk-na-zakaz")
def sborka_pk_na_zakaz_page():
    """Страница сборки ПК на заказ"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Сборка ПК на заказ и подбор комплектующих в Железнодорожном — от 2 500 ₽ | IT Сервис"
    page_data["tagline"] = "Профессиональная сборка игровых, офисных и рабочих ПК на заказ в Железнодорожном (Балашиха) на ул. Новая 8а: подбор комплектующих (500 ₽ — вычитается при заказе сборки), аккуратный кабель-менеджмент, настройка BIOS и XMP/EXPO, установка Windows и стресс-тестирование под нагрузкой."
    page_data["current_breadcrumb"] = "Сборка ПК на заказ"
    # Фиксированная цепочка крошек: Главная → Сборка ПК на заказ
    session['breadcrumb_path'] = ['/', '/services/sborka-pk-na-zakaz']
    session.modified = True
    return render_template("sborka_pk_na_zakaz.html", **page_data)


@app.route("/services/prodazha_materinskikh_plat_i_videokart_asus")
def prodazha_materinskikh_plat_i_videokart_asus_page():
    """Страница продажи видеокарт ASUS"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Продажа материнских плат и видеокарт ASUS в Железнодорожном на ул. Новая 8а | IT Сервис"
    page_data["tagline"] = "Продажа оригинальных материнских плат и видеокарт ASUS ROG Strix, TUF Gaming, Prime и Dual в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Проверка на стенде, гарантия от 12 месяцев."
    page_data["current_breadcrumb"] = "Продажа видеокарт ASUS"
    session["breadcrumb_path"] = ["/", "/services/prodazha_materinskikh_plat_i_videokart_asus"]
    session.modified = True
    return render_template("prodazha_materinskikh_plat_i_videokart_asus.html", **page_data)


@app.route("/services/nastrojka-printerov-etiketok")
def nastrojka_printerov_etiketok_page():
    """Страница настройки принтеров этикеток"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Подключение и настройка принтеров этикеток для WB, Ozon и Яндекс Маркета в Железнодорожном — от 1 000 ₽ | IT Сервис"
    page_data["tagline"] = "Подключение, установка драйверов, калибровка и настройка печати этикеток 58x40, 75x120 и DataMatrix Честный ЗНАК для Wildberries, Ozon, Яндекс Маркета и 1С в Железнодорожном (Балашиха) на ул. Новая 8а или удалённо через RuDesktop."
    page_data["current_breadcrumb"] = "Настройка принтеров этикеток"
    # Фиксированная цепочка крошек: Главная → Настройка принтеров этикеток
    session['breadcrumb_path'] = ['/', '/services/nastrojka-printerov-etiketok']
    session.modified = True
    return render_template("nastrojka_printerov_etiketok.html", **page_data)


@app.route("/services/nastrojka-crypto-pro")
def nastrojka_crypto_pro_page():
    """Страница настройки Crypto Pro"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Настройка ЛК ФНС и CryptoPro в Железнодорожном — от 1 500 ₽ | IT Сервис"
    page_data["tagline"] = "Настройка входа в ЛК ФНС (ИП, ООО, физлица), установка CryptoPro CSP 5.0 и браузерных плагинов, работа по МЧД и устранение ошибок сертификатов в Железнодорожном (Балашиха) на ул. Новая 8а или удалённо через RuDesktop."
    page_data["current_breadcrumb"] = "Настройка ЛК ФНС и Crypto Pro"
    # Фиксированная цепочка крошек: Главная → Настройка ЛК ФНС и Crypto Pro
    session['breadcrumb_path'] = ['/', '/services/nastrojka-crypto-pro']
    session.modified = True
    return render_template("nastrojka_crypto_pro.html", **page_data)


@app.route("/services/remont-pristavok")
def remont_pristavok_page():
    """Страница ремонта приставок"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт игровых приставок PS4, PS3, PS5 и Xbox в Железнодорожном (Балашиха) — ул. Новая 8а | IT Сервис"
    page_data["tagline"] = "Ремонт игровых приставок Sony PlayStation (PS4, PS3, PS5) и Xbox в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Диагностика 850 ₽ — 0 ₽ при ремонте. Чистка от пыли, замена термопасты, HDMI, SSD и стиков геймпадов, гарантия до 12 месяцев."
    page_data["current_breadcrumb"] = "Ремонт приставок"
    # Фиксированная цепочка крошек: Главная → Ремонт приставок
    session['breadcrumb_path'] = ['/', '/services/remont-pristavok']
    session.modified = True
    return render_template("remont_pristavok.html", **page_data)


@app.route("/services/remont-naushnikov")
def remont_naushnikov_page():
    """Страница ремонта наушников"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт наушников и гарнитур в Железнодорожном (Балашиха) — AirPods, JBL, Sony на ул. Новой 8а | IT Сервис"
    page_data["tagline"] = "Ремонт беспроводных TWS, накладных и игровых наушников в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Диагностика 850 ₽ — 0 ₽ при ремонте. Замена аккумуляторов, разъёмов, чистка сеток за 1–2 дня, гарантия до 12 месяцев."
    page_data["current_breadcrumb"] = "Ремонт наушников и гарнитур"
    # Фиксированная цепочка крошек: Главная → Ремонт наушников и гарнитур
    session['breadcrumb_path'] = ['/', '/services/remont-naushnikov']
    session.modified = True
    return render_template("remont_naushnikov.html", **page_data)


@app.route("/services/diagnostika-systemnyh-blokov")
def diagnostika_systemnyh_blokov_page():
    """Страница диагностики системных блоков"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Диагностика системных блоков в Железнодорожном (Балашиха) — 850 ₽ (0 ₽ при ремонте) | IT Сервис"
    page_data["tagline"] = "Аппаратная диагностика системных блоков (ПК) и проверка Б/У компьютеров перед покупкой в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Тестирование БП, видеокарты, материнской платы, ОЗУ и SSD. При ремонте — 0 ₽."
    page_data["current_breadcrumb"] = "Диагностика системных блоков"
    # Фиксированная цепочка крошек: Главная → Диагностика системных блоков
    session['breadcrumb_path'] = ['/', '/services/diagnostika-systemnyh-blokov']
    session.modified = True
    return render_template("diagnostika_systemnyh_blokov.html", **page_data)


@app.route("/services/remont-statsionarnyh-kompyuterov")
def remont_statsionarnyh_kompyuterov_page():
    """Страница ремонта стационарных компьютеров"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт стационарных компьютеров в Железнодорожном (Балашиха) — сервис на ул. Новой 8а | IT Сервис"
    page_data["tagline"] = "Ремонт системных блоков в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Диагностика 850 ₽ — 0 ₽ при ремонте. Ремонт в день обращения, гарантия от 6 месяцев. 5 минут пешком от ж/д станции Железнодорожная."
    page_data["current_breadcrumb"] = "Ремонт стационарных компьютеров"
    # Фиксированная цепочка крошек: Главная → Ремонт системных блоков → Ремонт стационарных компьютеров
    session['breadcrumb_path'] = ['/', '/services/remont-systemnyh-blokov', '/services/remont-statsionarnyh-kompyuterov']
    session.modified = True
    return render_template("remont_statsionarnyh_kompyuterov.html", **page_data)


@app.route("/services/remont-monoblokov")
def remont_monoblokov_page():
    """Страница ремонта моноблоков"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт и диагностика моноблоков в Железнодорожном — выбрать услугу | IT Сервис"
    page_data["tagline"] = "Диагностика и ремонт моноблоков в Железнодорожном (Балашиха) на ул. Новой 8а, ТЦ «Корона». Выберите нужный раздел: аппаратная проверка или ремонт с ценами и сроками."
    page_data["current_breadcrumb"] = "Ремонт моноблоков"
    # Фиксированная цепочка крошек для хаба: Главная → Ремонт моноблоков
    session['breadcrumb_path'] = ['/', '/services/remont-monoblokov']
    session.modified = True
    return render_template("remont_monoblokov.html", **page_data)


@app.route("/services/remont-monoblokov-zheleznodorozhny")
def remont_monoblokov_zheleznodorozhny_page():
    """Страница ремонта моноблоков в Железнодорожном"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт моноблоков в Железнодорожном (Балашиха) — цены и сроки на ул. Новой 8а | IT Сервис"
    page_data["tagline"] = "Ремонт моноблоков в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Диагностика 850 ₽ — 0 ₽ при ремонте. Ремонт в день обращения, гарантия до 12 месяцев. 5 минут пешком от ж/д станции Железнодорожная."
    page_data["current_breadcrumb"] = "Ремонт моноблоков в Железнодорожном"
    # Фиксированная цепочка крошек: Главная → Ремонт моноблоков → Ремонт моноблоков в Железнодорожном
    session['breadcrumb_path'] = ['/', '/services/remont-monoblokov', '/services/remont-monoblokov-zheleznodorozhny']
    session.modified = True
    return render_template("remont_monoblokov_zheleznodorozhny.html", **page_data)


@app.route("/services/remont-smartfonov-detail")
def remont_smartfonov_detail_page():
    """Страница ремонта смартфонов"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт смартфонов и планшетов в Железнодорожном (Балашиха) — цены и сроки на ул. Новой 8а | IT Сервис"
    page_data["tagline"] = "Профессиональный ремонт смартфонов и планшетов в мкр. Железнодорожный. Замена экранов, аккумуляторов, пайка материнских плат."
    page_data["current_breadcrumb"] = "Ремонт смартфонов и планшетов"
    return render_template("remont_smartfonov_detail.html", **page_data)


@app.route("/services/remont-televizorov")
def remont_televizorov_page():
    """Страница ремонта телевизоров"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт мониторов и телевизоров в Железнодорожном (Балашиха) — цены и сроки на ул. Новой 8а | IT Сервис"
    page_data["tagline"] = "Ремонт мониторов и телевизоров в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Диагностика 850 ₽ — 0 ₽ при ремонте. Ремонт подсветки, блоков питания, T-CON и разъёмов в день обращения, гарантия до 12 месяцев."
    page_data["current_breadcrumb"] = "Ремонт мониторов и телевизоров"
    # Фиксированная цепочка крошек: Главная → Ремонт мониторов и телевизоров
    session['breadcrumb_path'] = ['/', '/services/remont-televizorov']
    session.modified = True
    return render_template("remont_televizorov.html", **page_data)


@app.route("/services/remont-noutbukov")
def remont_noutbukov_page():
    """Страница ремонта ноутбуков"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Ремонт ноутбуков в Железнодорожном (Балашиха) — от 450 ₽ | IT Сервис"
    page_data["tagline"] = "Ремонт ноутбуков ASUS, Lenovo, HP, Acer, MSI, Apple MacBook, Huawei и Honor в Железнодорожном (Балашиха) на ул. Новая 8а: диагностика 850 ₽ (0 ₽ при ремонте), чистка от пыли, замена матрицы, клавиатуры, АКБ и разъёма питания, гарантия до 12 месяцев."
    page_data["current_breadcrumb"] = "Ремонт ноутбуков"
    # Фиксированная цепочка крошек: Главная → Ремонт ноутбуков
    session['breadcrumb_path'] = ['/', '/services/remont-noutbukov']
    session.modified = True
    return render_template("remont_noutbukov.html", **page_data)


@app.route("/directions/<slug>")
def direction_page(slug: str):
    """Страница направления (диагностика, ремонт, услуги и т.д.)"""
    # Брендовые страницы и remont-kompyuterov канонически живут под /services/
    if slug in DIRECTION_TO_SERVICE_REDIRECTS:
        return redirect(f'/services/{slug}', code=301)

    site_info = get_site_info()

    current_direction: Optional[Dict[str, Any]] = None
    for feature in site_info.get('features', []):
        if feature['slug'] == slug:
            current_direction = feature
            break

    if not current_direction:
        abort(404)

    assert current_direction is not None

    page_data = site_info.copy()
    page_data["title"] = f"{current_direction['title']} в Железнодорожном — IT Сервис"
    page_data["tagline"] = current_direction['text']
    page_data["current_direction"] = current_direction
    page_data["current_breadcrumb"] = current_direction['title']

    if slug == 'ustanovka-i-nastroyka-python-vscode-goland':
        page_data["title"] = "Установка и настройка Python, VS Code, PyCharm, GoLand — от 2 000 ₽ | IT Сервис"

    # Специальные данные для страницы "Профессиональный ремонт", "Диагностика" и "Ремонт компьютеров, ноутбуков, моноблоков"
    if slug in ["professionalnyj-remont", "diagnostika", "remont-kompyuterov-noutbukov-monoblokov"]:
        page_data["steps"] = [
            {"num": "1", "title": "Диагностика", "text": "Мастер осматривает устройство, выявляет неисправность и определяет стоимость ремонта."},
            {"num": "2", "title": "Согласование цены", "text": "Сообщаем вам точную стоимость и сроки ремонта. Работаем только после вашего согласия."},
            {"num": "3", "title": "Выполнение ремонта", "text": "Заменяем неисправные детали на оригинальные или сертифицированные аналоги. Проверяем работоспособность."},
            {"num": "4", "title": "Выдача с гарантией", "text": "Выдаём устройство с гарантийным талоном. Гарантия на работы от 6 месяцев."},
        ]
        page_data["faq"] = [
            {"q": "Какие виды техники вы ремонтируете?", "a": "Ремонтируем системные блоки, ноутбуки, моноблоки, смартфоны, планшеты, мониторы, телевизоры, наушники и гарнитуры."},
            {"q": "Сколько стоит диагностика?", "a": "Стоимость диагностики от 850 рублей. Если вы согласитесь на ремонт, стоимость диагностики вычитается из общей суммы ремонта."},
            {"q": "Какая гарантия на ремонт?", "a": "Гарантия на работы от 6 месяцев. Срок зависит от типа заменяемой детали и характера поломки."},
            {"q": "Делаете ли ремонт в день обращения?", "a": "Да, большинство неисправностей устраняем в день обращения. Сложные случаи занимают 1-3 дня."},
            {"q": "Используете ли оригинальные запчасти?", "a": "Используем оригинальные запчасти и сертифицированные аналоги. Все детали с гарантией от производителя."},
            {"q": "Можно ли оставить технику на хранение?", "a": "Да, храним технику до 30 дней бесплатно. После этого взимается плата за хранение."},
        ]

    # Специальные данные для страницы "Услуги"
    if slug == "uslugi":
        page_data["steps"] = [
            {"num": "1", "title": "Обращение", "text": "Вы приносите технику или оставляете заявку на сайте. Мастер принимает заказ и фиксирует проблему."},
            {"num": "2", "title": "Диагностика", "text": "Проводим бесплатную диагностику и определяем стоимость работ. Согласуем с вами цену и сроки."},
            {"num": "3", "title": "Выполнение работ", "text": "Ремонтируем, настраиваем или модернизируем технику. Используем качественные комплектующие."},
            {"num": "4", "title": "Сдача работы", "text": "Выдаём готовое устройство с гарантией. Объясняем, что было сделано и как пользоваться."},
        ]
        page_data["faq"] = [
            {"q": "Какие услуги вы оказываете?", "a": "Ремонт компьютеров и ноутбуков, диагностика, установка Windows и Linux, чистка от пыли, модернизация, настройка сетей, удаление вирусов."},
            {"q": "Сколько стоит диагностика?", "a": "Диагностика бесплатная при согласии на ремонт. Если вы откажетесь от ремонта, стоимость диагностики от 850 рублей."},
            {"q": "Какая гарантия на работы?", "a": "Гарантия на ремонтные работы от 6 месяцев, на установку ПО от 3 месяцев. Гарантийный талон выдаётся на все виды услуг."},
            {"q": "Работаете ли с организациями?", "a": "Да, обслуживаем частных клиентов и организации. Предоставляем договоры, счета и акты выполненных работ."},
            {"q": "Можно ли вызвать мастера на дом?", "a": "Да, выезд мастера на дом в Железнодорожном и Балашихе. Стоимость выезда зависит от расстояния и типа работ."},
            {"q": "Делаете ли вы модернизацию компьютеров?", "a": "Да, модернизируем системные блоки и ноутбуки: устанавливаем SSD, увеличиваем объём оперативной памяти, меняем видеокарты и процессоры."},
        ]
        page_data["services"] = site_info.get("services", [])

    return render_template("direction.html", **page_data)


@app.route("/services/prodazha-i-skupka-bu-kompyuterov")
def prodazha_i_skupka_bu_kompyuterov_page():
    """Страница продажи и скупки Б/У компьютеров"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Продажа и скупка Б/У компьютеров и ноутбуков в Железнодорожном (Балашиха) — ул. Новая 8а | IT Сервис"
    page_data["tagline"] = "Скупка и продажа проверенных Б/У компьютеров, системных блоков, ноутбуков и комплектующих в Железнодорожном (Балашиха) на ул. Новая 8а, ТЦ «Корона». Оценка при вас после осмотра, гарантия на Б/У технику от 14 дней до 3 месяцев."
    page_data["current_breadcrumb"] = "Продажа и скупка Б/У ПК"
    # Фиксированная цепочка крошек: Главная → Продажа и скупка Б/У ПК
    session['breadcrumb_path'] = ['/', '/services/prodazha-i-skupka-bu-kompyuterov']
    session.modified = True
    return render_template("prodazha_i_skupka_bu_kompyuterov.html", **page_data)


@app.route("/services/<slug>")
def service_page(slug: str):
    # ЭЦП канонически живёт на отдельной странице /nastrojka-ecp
    if slug == 'nastrojka-ecp':
        return redirect('/nastrojka-ecp', code=301)

    site_info = get_site_info()

    # Специальная обработка для remont-kompyuterov, remont-xiaomi, remont-redmi, remont-poco, remont-samsung, remont-apple, remont-realme, remont-huawei, remont-honor, remont-tecno и remont-infinix — используем direction.html
    if slug in ['remont-kompyuterov', 'remont-xiaomi', 'remont-redmi', 'remont-poco', 'remont-samsung', 'remont-apple', 'remont-realme', 'remont-huawei', 'remont-honor', 'remont-tecno', 'remont-infinix']:
        current_direction: Optional[Dict[str, Any]] = None
        for feature in site_info.get('features', []):
            if feature['slug'] == slug:
                current_direction = feature
                break
        if not current_direction:
            abort(404)
        assert current_direction is not None
        page_data = site_info.copy()
        page_data["title"] = f"{current_direction['title']} в Железнодорожном | IT Сервис"
        page_data["tagline"] = f"Услуги по {current_direction['seo_keyword']} в профессиональном сервисном центре на ул. Новая 8a. Звоните: {site_info.get('phone', '')}!"
        page_data["current_direction"] = current_direction
        page_data["current_breadcrumb"] = current_direction['title']
        return render_template("direction.html", **page_data)

    current_service: Optional[Dict[str, Any]] = None
    for service in site_info.get('services', []):
        if service['slug'] == slug:
            current_service = service
            break

    if not current_service:
        abort(404)

    assert current_service is not None

    page_data = site_info.copy()
    page_data["title"] = f"{current_service['title']} в Железнодорожном — IT Сервис"
    # Если у услуги задан кастомный description — используем его вместо шаблонного tagline
    page_data["tagline"] = current_service.get('description') or f"Профессиональный ремонт {current_service['seo_keyword']} в сервисном центре в Железнодорожном. Быстрая диагностика, честные цены и гарантия!"
    page_data["current_service"] = current_service
    page_data["current_breadcrumb"] = current_service['title']

    return render_template("service.html", **page_data)


@app.route("/unlock-smartphones")
def unlock_smartphones_page():
    """Страница разблокировки смартфонов"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Разблокировка смартфонов в Железнодорожном — от 1 500 ₽ | IT Сервис"
    page_data["tagline"] = "Профессиональная разблокировка смартфонов и планшетов в Железнодорожном. Снятие PIN/графического ключа от 1 500 ₽, FRP от 2 000 ₽, Mi Account и Huawei ID от 2 500 ₽."
    page_data["current_breadcrumb"] = "Разблокировка смартфонов"
    session["breadcrumb_path"] = ["/", "/unlock-smartphones"]
    return render_template("unlock_smartphones.html", **page_data)


@app.route("/submit-callback", methods=["POST"])
def submit_callback():
    data = request.get_json()
    if not data or 'name' not in data or 'phone' not in data:
        return jsonify({"success": False, "error": "Неполные данные"}), 400

    client_name = data.get('name', '')
    client_phone = data.get('phone', '')

    message_text = (
        f"🚨 НОВАЯ ЗАЯВКА С САЙТА it150.ru!\n\n"
        f"👤 Имя клиента: {client_name}\n"
        f"📞 Телефон: {client_phone}\n"
        f"📍 Локация: мкр. Железнодорожный"
    )

    bot_token = "f9LHodD0cOLb4_aiv1mUeV2QhSthPNmzFLzT-_dtpIjei5hOXJvo2Fko7droG2G06vPZP9CESvhY-vWbimuB"
    user_id = "21641785"
    api_url = "https://platform-api2.max.ru/messages"

    headers = {
        "Authorization": bot_token,
        "Content-Type": "application/json"
    }
    params = {"user_id": user_id}
    body = {"text": message_text}

    try:
        response = requests.post(
            api_url,
            headers=headers,
            params=params,
            json=body,
            verify='/etc/ssl/certs/ca-certificates.crt',
            timeout=10
        )
        if response.ok:
            return jsonify({"success": True})
        else:
            return jsonify({"success": False, "error": "Ошибка мессенджера"}), 500
    except requests.exceptions.SSLError as e:
        print(f"🔒 SSL-ошибка: {e}")
        return jsonify({"success": False, "error": "SSL сертификат"}), 500
    except Exception as e:
        print(f"Критическая ошибка сети на VPS Ubuntu: {e}")
        return jsonify({"success": False, "error": "Ошибка сервера"}), 500


@app.route('/robots.txt')
def robots_txt():
    """Динамически отдаем оптимизированный текст robots.txt напрямую из кода без редиректов"""
    from flask import make_response

    # Формируем контент единой чистой строкой, как в sitemap.xml
    txt_content = (
        "User-agent: Yandex\n"
        "Disallow: /submit-callback\n"
        "Disallow: /voprosy-masteru/send\n"
        "Disallow: /search\n"
        "Allow: /static/\n"
        "Sitemap: https://it150.ru/sitemap.xml\n"
        "\n"
        "User-agent: Googlebot\n"
        "Disallow: /submit-callback\n"
        "Disallow: /voprosy-masteru/send\n"
        "Disallow: /search\n"
        "Allow: /static/\n"
        "Sitemap: https://it150.ru/sitemap.xml\n"
        "\n"
        "User-agent: *\n"
        "Disallow: /submit-callback\n"
        "Disallow: /voprosy-masteru/send\n"
        "Disallow: /search\n"
        "Sitemap: https://it150.ru/sitemap.xml"
    )

    response = make_response(txt_content)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response


@app.route('/sitemap.xml')
def sitemap_xml():
    """Динамическая генерация sitemap.xml для Яндекса и Google"""
    from flask import make_response
    import datetime

    site_info = get_site_info()
    base_url = "https://it150.ru"
    now = datetime.datetime.now().strftime('%Y-%m-%d')

    xml_content = f'<?xml version="1.0" encoding="UTF-8"?>\n'
    # noinspection HttpUrlsUsage - стандартный namespace sitemap, не сетевой запрос
    xml_content += f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'

    # 1. Главная страница
    xml_content += f'  <url><loc>{base_url}/</loc><lastmod>{now}</lastmod><priority>1.0</priority></url>\n'

    # 2. Страницы направлений (slug'и с 301-редиректом на /services/ пропускаем)
    for feature in site_info.get('features', []):
        if feature and feature["slug"] not in DIRECTION_TO_SERVICE_REDIRECTS:
            xml_content += f'  <url><loc>{base_url}/directions/{feature["slug"]}</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n'

    # 3. Страницы услуг
    for service in site_info.get('services', []):
        if service:
            # slug с опечаткой (-ej) и nastrojka-ecp пропускаем: канонические URL добавлены вручную ниже
            if service["slug"] in ('prodazha-lazernyh-kartridzhej', 'nastrojka-ecp'):
                continue
            xml_content += f'  <url><loc>{base_url}/services/{service["slug"]}</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n'

    # 4. Ручные страницы с собственными шаблонами (не покрываются services.py)
    manual_pages = [
        ("/unlock-smartphones", "0.8"),
        ("/contacts", "0.5"),
        ("/services/diagnostika-systemnyh-blokov", "0.8"),
        ("/services/remont-statsionarnyh-kompyuterov", "0.8"),
        ("/services/remont-smartfonov-detail", "0.8"),
        ("/services/remont-monoblokov-zheleznodorozhny", "0.8"),
        ("/services/prodazha-lazernyh-kartridzhey", "0.8"),
    ]
    for path, priority in manual_pages:
        xml_content += f'  <url><loc>{base_url}{path}</loc><lastmod>{now}</lastmod><priority>{priority}</priority></url>\n'

    # 5. Страница политики конфиденциальности
    xml_content += f'  <url><loc>{base_url}/privacy</loc><lastmod>{now}</lastmod><priority>0.3</priority></url>\n'

    # 6. Страница настройки ЭЦП и Рутокенов
    xml_content += f'  <url><loc>{base_url}/nastrojka-ecp</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n'

    # 7. Раздел «Вопросы мастеру» и все опубликованные разборы
    xml_content += f'  <url><loc>{base_url}/voprosy-masteru</loc><lastmod>{now}</lastmod><priority>0.8</priority></url>\n'
    for qa in QA_ITEMS:
        xml_content += f'  <url><loc>{base_url}/voprosy-masteru/{qa["slug"]}</loc><lastmod>{qa.get("date_published", now)}</lastmod><priority>0.7</priority></url>\n'

    xml_content += f'</urlset>'

    response = make_response(xml_content)
    response.headers["Content-Type"] = "application/xml"
    return response


@app.route('/yandex_093274bd8c7e1538.html')
def yandex_verification():
    """Отдаем проверочный файл Яндекса из папки static, но по корневому адресу"""
    return app.send_static_file('yandex_093274bd8c7e1538.html')

@app.route("/google969b44c74adecf16.html")
def google_verification():
    # Отдаем роботу именно ту строчку, которую он ожидает увидеть внутри файла
    return "google-site-verification: google969b44c74adecf16.html"


@app.route(f"/{INDEXNOW_KEY}.txt")
def indexnow_key_file():
    """Файл подтверждения ключа IndexNow для Яндекса.
    Должен отдавать ровно ключ текстом, Content-Type: text/plain."""
    from flask import make_response
    response = make_response(INDEXNOW_KEY)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response

@app.route("/contacts")
def contacts_page():
    """Страница контактов сервисного центра с гео-SEO оптимизацией"""
    site_info = get_site_info()
    page_data = site_info.copy()

    # Формируем строго локальные SEO-метатеги под Яндекс и Google
    page_data["title"] = "Контакты сервисного центра IT Сервис в Железнодорожном (Балашиха) — ул. Новая 8а, ТЦ «Корона»"
    page_data[
        "tagline"] = "Адрес, телефон и схема проезда в сервисный центр IT Сервис: г. Балашиха, мкрн. Железнодорожный, ул. Новая, д. 8а, ТЦ «Корона», 1 этаж (5 минут от ж/д ст. Железнодорожная). Работаем ежедневно с 09:00 до 20:00 без выходных."
    page_data["current_breadcrumb"] = "Контакты"
    # Фиксированная цепочка крошек: Главная → Контакты
    session['breadcrumb_path'] = ['/', '/contacts']
    session.modified = True

    return render_template("contacts.html", **page_data)


@app.route("/privacy")
def privacy_page():
    """Страница политики конфиденциальности с SEO-оптимизацией"""
    site_info = get_site_info()
    page_data = site_info.copy()

    # Формируем SEO-метатеги для страницы политики конфиденциальности
    page_data["title"] = "Политика конфиденциальности и обработки персональных данных — IT Сервис"
    page_data["tagline"] = "Политика конфиденциальности IT Сервис. Сбор и обработка персональных данных клиентов сервисного центра в Железнодорожном."
    page_data["current_breadcrumb"] = "Политика конфиденциальности"

    return render_template("privacy.html", **page_data)


@app.route("/nastrojka-ecp")
def nastrojka_ecp_page():
    """Страница настройки ЭЦП и Рутокенов"""
    site_info = get_site_info()
    page_data = site_info.copy()

    # Формируем SEO-метатеги для страницы настройки ЭЦП
    page_data["title"] = "Настройка ЭЦП, КриптоПро и Рутокенов в Железнодорожном (Балашиха) — от 1 500 ₽ | IT Сервис"
    page_data["tagline"] = "Настройка электронной подписи (ЭЦП), КриптоПро CSP, плагина Госуслуг, Рутокен и JaCarta в Железнодорожном (Балашиха) на ул. Новая 8а или удалённо через RuDesktop. Подготовка рабочего места для ФНС, торгов, ЕГАИС, Честного ЗНАКа и 1С."
    page_data["current_breadcrumb"] = "Настройка ЭЦП и КриптоПро"
    # Фиксированная цепочка крошек: Главная → Настройка ЭЦП
    session['breadcrumb_path'] = ['/', '/nastrojka-ecp']
    session.modified = True

    return render_template("nastrojka_ecp.html", **page_data)


def send_max_message(message_text):
    """Отправка уведомления владельцу сайта через MAX-мессенджер.
    Возвращает True при успехе, False при любой ошибке."""
    bot_token = "f9LHodD0cOLb4_aiv1mUeV2QhSthPNmzFLzT-_dtpIjei5hOXJvo2Fko7droG2G06vPZP9CESvhY-vWbimuB"
    user_id = "21641785"
    api_url = "https://platform-api2.max.ru/messages"

    headers = {
        "Authorization": bot_token,
        "Content-Type": "application/json"
    }
    params = {"user_id": user_id}
    body = {"text": message_text}

    try:
        response = requests.post(
            api_url,
            headers=headers,
            params=params,
            json=body,
            verify='/etc/ssl/certs/ca-certificates.crt',
            timeout=10
        )
        return response.ok
    except Exception as e:
        print(f"Ошибка отправки уведомления в MAX: {e}")
        return False


@app.route("/voprosy-masteru")
def qa_list():
    """Раздел «Вопросы мастеру»: форма обращения + список опубликованных разборов"""
    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = "Вопросы мастеру и разборы поломок в Железнодорожном — IT Сервис"
    page_data["tagline"] = "Задайте вопрос мастеру IT Сервис: разборы поломок компьютеров, ноутбуков, смартфонов и ответы на частые вопросы в Железнодорожном (Балашиха)."
    page_data["current_breadcrumb"] = "Вопросы мастеру"
    page_data["qa_items"] = QA_ITEMS
    page_data["qa_device_types"] = QA_DEVICE_TYPES
    page_data["qa_categories"] = QA_CATEGORIES
    return render_template("qa_list.html", **page_data)


@app.route("/voprosy-masteru/send", methods=["POST"])
def qa_send():
    """Приём вопроса мастеру из умной формы (JSON).
    Уведомление уходит в MAX-мессенджер (тот же API, что и «Заказать звонок» —
    там телефон обязателен только в Python-валидации, сам API принимает чистый текст).
    Каждый вопрос дополнительно сохраняется в questions_log.txt — обращение не теряется.
    Honeypot-поле website — защита от спама."""
    data = request.get_json(silent=True) or {}

    # Honeypot: боты заполняют скрытое поле — имитируем успех, ничего не отправляя
    if data.get('website'):
        return jsonify({"success": True})

    question = (data.get('question') or '').strip()
    if not question:
        return jsonify({"success": False, "error": "Опишите вопрос подробнее"}), 400

    device_code = (data.get('device_type') or '').strip()
    device_label = next((t['label'] for t in QA_DEVICE_TYPES if t['code'] == device_code), device_code or 'Не указано')

    details = data.get('details') or {}
    details_lines = []
    for key, value in details.items():
        if value:
            details_lines.append(f"  • {key}: {value}")
    details_text = "\n".join(details_lines) if details_lines else "  —"

    client_name = (data.get('name') or '').strip() or 'Не указано'
    client_contact = (data.get('contact') or '').strip() or 'Не указан (ответ на сайте)'

    message_text = (
        "📩 Новый вопрос мастеру с сайта it150.ru\n\n"
        f"🖥 Устройство / задача: {device_label}\n"
        f"📝 Детали:\n{details_text}\n"
        f"❓ Вопрос:\n{question}\n\n"
        f"👤 Имя: {client_name}\n"
        f"📞 Контакт для связи: {client_contact}\n"
        "📍 Локация: мкр. Железнодорожный"
    )

    # Резервное сохранение каждого обращения в файл — ничего не теряется
    log_path = os.path.join(app.root_path, 'questions_log.txt')
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f"===== {timestamp} =====\n{message_text}\n\n")
    except Exception as e:
        print(f"Ошибка записи в questions_log.txt: {e}")

    # Отправка в MAX. Если не удалось (например, localhost без доступа к API) —
    # вопрос уже сохранён в лог, пользователю не возвращаем ошибку.
    if send_max_message(message_text):
        print(f"[{timestamp}] Вопрос мастеру отправлен в MAX и записан в questions_log.txt")
    else:
        print(f"[{timestamp}] ВНИМАНИЕ: не удалось отправить вопрос в MAX. "
              f"Вопрос сохранён в questions_log.txt")

    return jsonify({
        "success": True,
        "message": "Спасибо! Вопрос отправлен мастеру. Мы разберём ситуацию и опубликуем ответ в этом разделе в течение 1–2 дней (или свяжемся с вами, если вы оставили контакты)."
    })


@app.route("/voprosy-masteru/<slug>")
def qa_detail(slug):
    """Страница отдельного разбора вопроса мастеру"""
    item = next((qa for qa in QA_ITEMS if qa['slug'] == slug), None)
    if item is None:
        abort(404)

    site_info = get_site_info()
    page_data = site_info.copy()
    page_data["title"] = f"{item['title']} — IT Сервис"
    page_data["tagline"] = item['short_answer']
    page_data["current_breadcrumb"] = item['title']
    page_data["qa_item"] = item

    # Похожие разборы мастера: сначала статьи из той же категории, затем добор из общего списка
    related_qa = [qa for qa in QA_ITEMS if qa['category'] == item['category'] and qa['slug'] != slug][:3]
    if len(related_qa) < 3:
        for qa in QA_ITEMS:
            if len(related_qa) >= 3:
                break
            if qa['slug'] != slug and qa not in related_qa:
                related_qa.append(qa)
    page_data["related_qa"] = related_qa

    # Гарантируем крошку «Вопросы мастеру» даже при прямом заходе на страницу разбора
    path_history = session.get('breadcrumb_path', [])
    if '/voprosy-masteru' not in path_history:
        path_history.append('/voprosy-masteru')
        session['breadcrumb_path'] = path_history
        session.modified = True

    return render_template("qa_detail.html", **page_data)


@app.route("/search")
def search_page():
    """Поиск по сайту: услуги и направления"""
    query = request.args.get('q', '').strip().lower()
    
    # Если запрос пустой — редирект на главную
    if not query:
        return redirect('/')
    
    site_info = get_site_info()
    results = []
    seen_urls = set()

    def add_result(res_type, title, url, description):
        """Добавляет результат в выдачу, если URL ещё не встречался (защита от дублей)"""
        if url in seen_urls:
            return
        seen_urls.add(url)
        results.append({
            'type': res_type,
            'title': title,
            'url': url,
            'description': description
        })

    # Ищем по направлениям
    for feature in site_info.get('features', []):
        search_text = f"{feature['title']} {feature['seo_keyword']} {feature['text']}".lower()
        if query in search_text:
            add_result('Направление', feature['title'], f'/directions/{feature["slug"]}', feature['text'])

    # Ищем по услугам
    for service in site_info.get('services', []):
        search_text = f"{service['title']} {service['seo_keyword']}".lower()
        if query in search_text:
            # Определяем правильный URL для услуги
            if service['slug'] == 'nastrojka-ecp':
                url = '/nastrojka-ecp'
            elif service['slug'] == 'remont-kompyuterov':
                url = '/directions/remont-kompyuterov-noutbukov-monoblokov'
            elif service['slug'] == 'prodazha-lazernyh-kartridzhej':
                url = '/services/prodazha-lazernyh-kartridzhey'
            else:
                url = f'/services/{service["slug"]}'

            add_result('Услуга', service['title'], url,
                       f"Услуга: {service['title']} в Железнодорожном (ул. Новая 8а, ТЦ «Корона»)")

    # Ищем на странице контактов
    contact_search = f"контакты {site_info.get('address', '')} {site_info.get('phone', '')}".lower()
    if query in contact_search:
        add_result('Страница', 'Контакты сервисного центра', '/contacts',
                   'Адрес, телефон и график работы')

    # Ищем на странице настройки ЭЦП
    ecp_search = "настройка эцп рутокен криптопро фнс".lower()
    if query in ecp_search:
        add_result('Страница', 'Настройка ЭЦП и Рутокенов', '/nastrojka-ecp',
                   'Профессиональные услуги по подключению и настройке ЭЦП')

    # Ищем на странице разблокировки смартфонов
    unlock_search = "разблокировка смартфонов блокировка пароль графический ключ frp mi account huawei id google аккаунт сброс пароля unlock iphone samsung xiaomi honor infinix tecno realme планшет".lower()
    if query in unlock_search:
        add_result('Страница', 'Разблокировка смартфонов', '/unlock-smartphones',
                   'Профессиональная разблокировка смартфонов и планшетов в мкр. Железнодорожный')

    # Ищем на странице диагностики системных блоков
    sysblock_diag_search = "диагностика системного блока системных блоков проверка бу пк перед покупкой авито тестирование видеокарты блока питания материнской платы".lower()
    if query in sysblock_diag_search:
        add_result('Услуга', 'Диагностика системных блоков', '/services/diagnostika-systemnyh-blokov',
                   'Аппаратная диагностика ПК и проверка Б/У компьютеров в Железнодорожном')

    # Ищем на странице диагностики компьютеров
    pc_diag_search = "диагностика компьютеров системных блоков проверка блока питания материнской платы оперативной памяти hdd ssd видеокарта bsod синий экран перегрев зависание железнодорочный балашиха".lower()
    if query in pc_diag_search:
        add_result('Направление', 'Диагностика компьютеров', '/directions/diagnostika-kompyuterov',
                   'Профессиональная аппаратная и программная диагностика ПК в Железнодорожном')

    # Ищем на странице диагностики смартфонов
    phone_diag_search = "диагностика смартфонов мобильных телефонов аккумулятор контроллер питания дисплейный модуль шлейфы iphone samsung xiaomi honor huawei realme poco tecno infinix железнодорочный балашиха".lower()
    if query in phone_diag_search:
        add_result('Направление', 'Диагностика смартфонов', '/directions/diagnostika-smartfonov',
                   'Профессиональная диагностика мобильных телефонов и смартфонов в Железнодорожном')

    # Ищем на странице ремонта компьютеров
    pc_repair_search = "ремонт компьютеров системный блок системных блоков замена видеокарты процессора блока питания ремонт материнской платы чистка от пыли замена термопасты ремонт ПК железнодорочный балашиха".lower()
    if query in pc_repair_search:
        add_result('Услуга', 'Ремонт компьютеров', '/services/remont-kompyuterov',
                   'Профессиональный ремонт компьютеров и системных блоков в Железнодорожном')

    # Ищем на странице продажи и скупки Б/У компьютеров
    bu_pc_search = "скупка бу компьютеров продажа системных блоков ноутбуков видеокарт мониторов оценка выкуп трейд-ин железнодорожный балашиха".lower()
    if query in bu_pc_search:
        add_result('Услуга', 'Продажа и скупка Б/У ПК', '/services/prodazha-i-skupka-bu-kompyuterov',
                   'Скупка и продажа проверенных Б/У компьютеров и комплектующих в Железнодорожном')

    # Ищем на странице диагностики мониторов и телевизоров
    monitor_search = "диагностика мониторов телевизоров жк led oled проверка блока питания инвертор подсветки матрица материнская плата нет изображения полосы помехи балашиха железнодорочный".lower()
    if query in monitor_search:
        add_result('Направление', 'Диагностика мониторов и телевизоров', '/directions/diagnostika-monitorov-i-televizorov',
                   'Профессиональная диагностика мониторов и телевизоров в Железнодорожном')

    # Ищем на странице диагностики наушников и гарнитур
    headphones_search = "диагностика наушников гарнитур bluetooth airpods jbl sony marshall проверка динамиков микрофонов зарядки разъёмов плат сопряжения балашиха железнодорочный".lower()
    if query in headphones_search:
        add_result('Направление', 'Диагностика наушников и гарнитур', '/directions/diagnostika-naushnikov-i-garitur',
                   'Профессиональная диагностика наушников и гарнитур в Железнодорожном')
    
    # Ищем на странице ремонта Xiaomi
    xiaomi_search = "ремонт xiaomi редми поко redmi poco замена экрана аккумулятора разъем зарядки вода удар балашиха железнодорочный".lower()
    if query in xiaomi_search:
        add_result('Услуга', 'Ремонт Xiaomi', '/services/remont-xiaomi',
                   'Профессиональный ремонт смартфонов Xiaomi, Redmi, Poco в Железнодорожном')
    
    # Ищем на странице помощи селлерам
    seller_search = "помощь селлерам маркетплейсов wildberries ozon криптопро рутокен эцп этикетки термопринтер рабочее место фбо фбс маркировка честный знак".lower()
    if query in seller_search:
        add_result('Направление', 'Помощь селлерам маркетплейсов', '/directions/pomoshch-selleram-marketplejsov',
                   'Комплексная техническая поддержка селлеров для выхода и стабильной работы на маркетплейсах')
    
    # Ищем на странице разработки сайтов
    webdev_search = "разработка сайтов лендинг корпоративный сайт интернет магазин seo вёрстка программирование продвижение балашиха железнодорочный".lower()
    if query in webdev_search:
        add_result('Направление', 'Разработка и продвижение сайтов', '/directions/razrabotka-i-prodvizhenie-sajtov',
                   'Разработка сайтов под ключ в Железнодорожном (Балашиха)')
    
    # Ищем на странице копировальных услуг
    copy_search = "копировальные услуги печать ксерокопия сканирование ламинирование печать а4 цветная чёрно белая этикетки тираж балашиха железнодорочный".lower()
    if query in copy_search:
        add_result('Направление', 'Копировальные услуги и печать', '/directions/kopirovalnye-uslugi-i-pechat',
                   'Копировальные услуги и печать в Балашихе (мкр. Железнодорожный)')
    
    # Ищем на странице ремонта системных блоков
    pc_repair_search = "ремонт системных блоков ремонт компьютеров диагностика блока питания материнской платы видеокарты оперативной памяти замена термопасты чистка от пыли залитие балашиха железнодорочный".lower()
    if query in pc_repair_search:
        add_result('Услуга', 'Ремонт системных блоков', '/services/remont-systemnyh-blokov',
                   'Профессиональный ремонт системных блоков в Железнодорожном')
    
    # Ищем на странице ремонта моноблоков в Железнодорожном
    monoblock_search = "ремонт моноблоков imac apple lenovo ideacentre hp dell acer asus msi huawei matestation honor xiaomi maibenben chuwi dexp iru hiper teclast sony vaio чистка моноблока замена матрицы блока питания ssd озу железнодорожный балашиха".lower()
    if query in monoblock_search:
        add_result('Услуга', 'Ремонт моноблоков в Железнодорожном', '/services/remont-monoblokov-zheleznodorozhny',
                   'Ремонт моноблоков Apple iMac, Lenovo, HP, Dell в Железнодорожном')
    
    # Ищем на странице ремонта телевизоров и мониторов
    tv_search = "ремонт телевизоров мониторов подсветка матрица блок питания t-con hdmi samsung lg philips sony xiaomi redmi huawei honor haier hisense tcl sber сбер яндекс тв tuvio skyworth bbk dexp digma hyundai hartens harper starwind supra mystery polarline kivi iffalcon thomson grundig toshiba panasonic jvc sharp витязь горизонт рубин dell asus acer aoc benq hp msi gigabyte viewsonic iiyama nec ardor thunderobot sanc oled qled led smart tv железнодорожный балашиха".lower()
    if query in tv_search:
        add_result('Услуга', 'Ремонт мониторов и телевизоров', '/services/remont-televizorov',
                   'Ремонт телевизоров и мониторов в Железнодорожном')
    
    # Ищем на странице ремонта Redmi
    redmi_search = "ремонт redmi редми замена экрана аккумулятора разъем зарядки вода удар mi poco замена дисплей балашиха железнодорочный".lower()
    if query in redmi_search:
        add_result('Услуга', 'Ремонт Redmi', '/services/remont-redmi',
                   'Профессиональный ремонт смартфонов Redmi в Железнодорожном')
    
    # Ищем на странице ремонта POCO
    poco_search = "ремонт poco poco phone pocophone замена экрана аккумулятора разъем зарядка вода удар замена дисплей балашиха железнодорочный f3 f4 f5 f6 f7 x3 x4 x5 x6 m5 m6 m7".lower()
    if query in poco_search:
        add_result('Услуга', 'Ремонт POCO', '/services/remont-poco',
                   'Профессиональный ремонт смартфонов POCO в Железнодорожном')
    
    # Ищем на странице ремонта Samsung
    samsung_search = "ремонт samsung samsung galaxy замена экрана аккумулятора разъем зарядка вода удар замена дисплей балашиха железнодорочный s21 s22 s23 s24 a52 a53 a54 a55 a71 a72 note20 note10".lower()
    if query in samsung_search:
        add_result('Услуга', 'Ремонт Samsung', '/services/remont-samsung',
                   'Профессиональный ремонт смартфонов Samsung в Железнодорожном')
    
    # Ищем на странице ремонта Apple
    apple_search = "ремонт apple iphone замена экрана аккумулятора разъем зарядка вода удар замена дисплей балашиха железнодорочный 15 14 13 12 11 pro max se xs xr x 8 7 6".lower()
    if query in apple_search:
        add_result('Услуга', 'Ремонт Apple', '/services/remont-apple',
                   'Профессиональный ремонт смартфонов Apple iPhone в Железнодорожном')
    
    # Ищем на странице ремонта Realme
    realme_search = "ремонт realme realme narzo замена экрана аккумулятора разъем зарядка вода удар замена дисплей балашиха железнодорочный gt narzo 10 11 12 13 14 15 20 21 22 23 25 30 31 32 33 40 50 60 70".lower()
    if query in realme_search:
        add_result('Услуга', 'Ремонт Realme', '/services/remont-realme',
                   'Профессиональный ремонт смартфонов Realme в Железнодорожном')
    
    # Ищем на странице ремонта Huawei
    huawei_search = "ремонт huawei huawei p30 p40 p50 p60 p70 nova замена экрана аккумулятора разъем зарядка вода удар замена дисплей балашиха железнодорочный y9 y7 y6 y5".lower()
    if query in huawei_search:
        add_result('Услуга', 'Ремонт Huawei', '/services/remont-huawei',
                   'Профессиональный ремонт смартфонов Huawei в Железнодорожном')
    
    # Ищем на странице ремонта Honor
    honor_search = "ремонт honor honor x honor 90 honor 200 honor magic замена экрана аккумулятора разъем зарядка вода удар замена дисплей балашиха железнодорочный 9 9a 9pro 9x 9x pro 6a 7a 8a 9a 6 7 8 9 9i 9c".lower()
    if query in honor_search:
        add_result('Услуга', 'Ремонт Honor', '/services/remont-honor',
                   'Профессиональный ремонт смартфонов Honor в Железнодорожном')
    
    # Ищем на странице ремонта Tecno
    tecno_search = "ремонт tecno tecno spark camon spark go spark pro spark pop camon 12 13 14 15 16 17 18 20 30 40 pop 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15".lower()
    if query in tecno_search:
        add_result('Услуга', 'Ремонт Tecno', '/services/remont-tecno',
                   'Профессиональный ремонт смартфонов Tecno в Железнодорожном')
    
    # Ищем на странице ремонта Infinix
    infinix_search = "ремонт infinix infinix note hot zero note 10 11 12 13 14 20 30 40 50 60 70 zero 30 40 note 10 pro note 12 pro note 30 pro note 40 pro".lower()
    if query in infinix_search:
        add_result('Услуга', 'Ремонт Infinix', '/services/remont-infinix',
                   'Профессиональный ремонт смартфонов Infinix в Железнодорожном')
    
    # Ищем на странице ремонта смартфонов
    phone_repair_search = "ремонт смартфонов замена экрана аккумулятора разъём зарядки water face id стекло дисплей модуль iphone samsung xiaomi redmi poco honor huawei realme infinix tecno".lower()
    if query in phone_repair_search:
        add_result('Услуга', 'Ремонт смартфонов и планшетов', '/services/remont-smartfonov',
                   'Профессиональный ремонт смартфонов и планшетов в Железнодорожном')
    
    # Ищем на странице ремонта стационарных компьютеров (с ценами)
    stpc_search = "ремонт стационарных компьютеров системный блок системных блоков пк блок питания материнская плата видеокарта оперативная память ssd hdd чистка термопаста перегрев не включается железнодорожный балашиха".lower()
    if query in stpc_search:
        add_result('Услуга', 'Ремонт стационарных компьютеров', '/services/remont-statsionarnyh-kompyuterov',
                   'Ремонт стационарных компьютеров и системных блоков в Железнодорожном — цены и сроки')

    # Ищем на странице ремонта смартфонов с ценами
    sp_detail_search = "цены ремонт смартфонов планшетов замена дисплея экрана стекла аккумулятора батареи разъема зарядки после воды iphone samsung xiaomi redmi poco honor huawei realme железнодорожный балашиха".lower()
    if query in sp_detail_search:
        add_result('Услуга', 'Ремонт смартфонов и планшетов — цены', '/services/remont-smartfonov-detail',
                   'Ремонт смартфонов и планшетов в Железнодорожном — цены и сроки на ул. Новой 8а')

    # Ищем на хабе ремонта моноблоков
    monoblok_hub_search = "ремонт моноблоков диагностика моноблоков выбор услуги железнодорожный балашиха".lower()
    if query in monoblok_hub_search:
        add_result('Услуга', 'Ремонт и диагностика моноблоков', '/services/remont-monoblokov',
                   'Диагностика и ремонт моноблоков в Железнодорожном — выбор раздела')

    # Ищем на странице ремонта ноутбуков
    noutbuk_search = "ремонт ноутбуков замена матрицы экрана клавиатуры аккумулятора батареи разъема питания чистка от пыли термопаста петли корпус залитие asus lenovo hp acer msi apple macbook dell железнодорожный балашиха".lower()
    if query in noutbuk_search:
        add_result('Услуга', 'Ремонт ноутбуков', '/services/remont-noutbukov',
                   'Профессиональный ремонт ноутбуков в Железнодорожном')

    # Ищем на странице ремонта игровых приставок
    pristavki_search = "ремонт игровых приставок консолей xbox one series sony playstation ps4 ps5 чистка термопаста жидкий металл hdmi геймпад джойстик привод дисков железнодорожный балашиха".lower()
    if query in pristavki_search:
        add_result('Услуга', 'Ремонт игровых приставок', '/services/remont-pristavok',
                   'Ремонт игровых приставок Xbox и Sony PlayStation в Железнодорожном')

    # Ищем на странице ремонта наушников и гарнитур
    naushniki_search = "ремонт наушников гарнитур проводных беспроводных bluetooth airpods jbl sony marshall hyperx logitech замена динамика аккумулятора разъема амбушюр железнодорожный балашиха".lower()
    if query in naushniki_search:
        add_result('Услуга', 'Ремонт наушников и гарнитур', '/services/remont-naushnikov',
                   'Профессиональный ремонт наушников и гарнитур в Железнодорожном')

    # Ищем на странице сборки ПК на заказ
    sborka_search = "сборка пк компьютера на заказ игровой офисный подбор комплектующих процессор видеокарта материнская плата корпус охлаждение кабель-менеджмент xmp expo bios стресс-тест рабочая станция сжо водяное охлаждение dns ситилинк озон железнодорожный балашиха".lower()
    if query in sborka_search:
        add_result('Услуга', 'Сборка ПК на заказ', '/services/sborka-pk-na-zakaz',
                   'Сборка игровых и офисных ПК на заказ в Железнодорожном')

    # Ищем на странице чистки от пыли и замены термопасты
    chistka_search = "чистка от пыли замена термопасты термопрокладок системы охлаждения перегрев шумит кулер греется компьютер ноутбук железнодорожный балашиха".lower()
    if query in chistka_search:
        add_result('Услуга', 'Чистка от пыли и замена термопасты', '/services/chistka-ot-pyli-i-zamena-termo-pasty',
                   'Чистка системы охлаждения и замена термопасты для ПК и ноутбуков в Железнодорожном')

    # Ищем на странице настройки Crypto Pro
    crypto_search = "криптопро crypto pro cryptopro лк фнс личный кабинет фнс налоговая ифнс мчд доверенность ошибка 1603 capitool проверка защищенного соединения перевыпуск сертификата железнодорожный балашиха".lower()
    if query in crypto_search:
        add_result('Услуга', 'Настройка Crypto Pro', '/services/nastrojka-crypto-pro',
                   'Настройка КриптоПро, ЛК ФНС и ЭЦП в Железнодорожном')

    # Ищем на странице настройки принтеров этикеток
    printer_search = "настройка принтеров этикеток этикетки термопринтер штрихкод честный знак wildberries ozon yandex market xprinter tsc godex mertech атол atol honeywell gprinter hprt bixolon brother zebra citizen железнодорожный балашиха".lower()
    if query in printer_search:
        add_result('Услуга', 'Настройка принтеров этикеток', '/services/nastrojka-printerov-etiketok',
                   'Настройка термопринтеров этикеток и штрихкодов для маркетплейсов в Железнодорожном')

    # Ищем на странице продажи лазерных картриджей
    cartridge_search = "продажа лазерных картриджей купить картридж принтер мфу hp canon brother samsung kyocera тонер железнодорожный балашиха".lower()
    if query in cartridge_search:
        add_result('Услуга', 'Продажа лазерных картриджей', '/services/prodazha-lazernyh-kartridzhey',
                   'Продажа новых лазерных картриджей для принтеров и МФУ в Железнодорожном')

    # Ищем на странице продажи материнских плат и видеокарт ASUS
    asus_search = "продажа видеокарт материнских плат asus купить видеокарту материнку комплектующие железнодорожный балашиха".lower()
    if query in asus_search:
        add_result('Услуга', 'Продажа материнских плат и видеокарт ASUS', '/services/prodazha_materinskikh_plat_i_videokart_asus',
                   'Продажа материнских плат и видеокарт ASUS в Железнодорожном')

    # Ищем на странице диагностики моноблоков
    monoblok_diag_search = "диагностика моноблоков проверка матрицы блока питания материнской платы перегрев imac lenovo hp dell железнодорожный балашиха".lower()
    if query in monoblok_diag_search:
        add_result('Направление', 'Диагностика моноблоков', '/directions/diagnostika-monoblokov',
                   'Профессиональная диагностика моноблоков в Железнодорожном')

    # Ищем на странице установки и настройки Python, VS Code, PyCharm, GoLand
    devtools_search = "установка настройка python vs code pycharm goland ide программирование среда разработки железнодорожный балашиха".lower()
    if query in devtools_search:
        add_result('Направление', 'Установка и настройка Python, VS Code, PyCharm, GoLand', '/directions/ustanovka-i-nastroyka-python-vscode-goland',
                   'Установка и настройка сред разработки в Железнодорожном')

    # Ищем по опубликованным разборам «Вопросы мастеру»
    for qa in QA_ITEMS:
        qa_text = f"{qa['title']} {qa['question']} {' '.join(qa['answer_paragraphs'])} {qa['category_label']}".lower()
        if query in qa_text:
            add_result('Вопрос мастеру', qa['title'], f"/voprosy-masteru/{qa['slug']}", qa['short_answer'])

    page_data = site_info.copy()
    page_data['title'] = f"Результаты поиска: {query} — IT Сервис"
    page_data['tagline'] = f"Поиск по запросу: {query}. Найдено результатов: {len(results)}"
    page_data['search_query'] = query
    page_data['search_results'] = results
    page_data['current_breadcrumb'] = 'Поиск'

    return render_template("search.html", **page_data)


if __name__ == '__main__':
    # Слушаем порт 5001, так как его жестко требует прокси-конфиг Nginx на VPS
    app.run(host='0.0.0.0', port=5001, debug=True)
