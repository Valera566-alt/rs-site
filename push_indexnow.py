#!/usr/bin/env python3
"""Отправка URL сайта в Яндекс через протокол IndexNow.

Режимы:
    python push_indexnow.py --all      — отправить все URL из sitemap.xml
    python push_indexnow.py            — отправить только URL с lastmod = сегодня
    python push_indexnow.py --dry-run  — показать URL без отправки в сеть
    python push_indexnow.py --all --dry-run — показать все URL без отправки
"""
import argparse
import datetime
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, '/home/fenix/Документы/rs-site')

from app import app, INDEXNOW_KEY

INDEXNOW_ENDPOINT = "https://yandex.com/indexnow"
HOST = "it150.ru"
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def fetch_sitemap_urls():
    """Парсит /sitemap.xml через test_client и возвращает [(url, lastmod), ...]."""
    client = app.test_client()
    response = client.get('/sitemap.xml')
    if response.status_code != 200:
        raise RuntimeError(f"sitemap.xml вернул {response.status_code}")

    root = ET.fromstring(response.get_data(as_text=True))
    entries = []
    for url_el in root.findall(f"{SITEMAP_NS}url"):
        loc = url_el.findtext(f"{SITEMAP_NS}loc")
        lastmod = url_el.findtext(f"{SITEMAP_NS}lastmod") or ""
        if loc:
            entries.append((loc, lastmod))
    return entries


def main():
    parser = argparse.ArgumentParser(description="IndexNow push для it150.ru")
    parser.add_argument("--all", action="store_true",
                        help="отправить все URL из sitemap.xml")
    parser.add_argument("--dry-run", action="store_true",
                        help="только показать URL, не отправлять в сеть")
    args = parser.parse_args()

    entries = fetch_sitemap_urls()
    today = datetime.date.today().isoformat()

    if args.all:
        selected = entries
        mode = "ВСЕ URL"
    else:
        selected = [(u, d) for u, d in entries if d == today]
        mode = f"URL с lastmod = {today}"

    urls = [u for u, _ in selected]
    print(f"Режим: {mode}")
    print(f"Найдено URL в sitemap: {len(entries)}")
    print(f"К отправке: {len(urls)}")

    if args.dry_run:
        print("\n--dry-run: список URL --")
        for u in urls:
            print(f"  {u}")
        return

    if not urls:
        print("Нет URL для отправки — выходим.")
        return

    payload = {
        "host": HOST,
        "key": INDEXNOW_KEY,
        "keyLocation": f"https://{HOST}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }

    import requests
    try:
        resp = requests.post(INDEXNOW_ENDPOINT, json=payload, timeout=30)
        print(f"\nОтправлено URL: {len(urls)}")
        print(f"Ответ Яндекса: HTTP {resp.status_code}")
        if resp.text:
            print(f"Тело ответа: {resp.text[:500]}")
    except Exception as e:
        print(f"Ошибка отправки: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
