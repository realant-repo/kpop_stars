import xml.etree.ElementTree as ET
from http_utils import get as http_get
from urllib.parse import quote_plus


def fetch_google_news_rss(query, max_items=5):
    url = f'https://news.google.com/rss/search?q={quote_plus(query)}'
    try:
        r = http_get(url, headers={'User-Agent': 'kpop-site-crawler/1.0'}, timeout=8)
        if r.status_code != 200:
            return []
        root = ET.fromstring(r.content)
    except Exception:
        return []
    items = []
    for item in root.findall('.//item')[:max_items]:
        title = item.findtext('title') or ''
        link = item.findtext('link') or ''
        pub = item.findtext('pubDate') or ''
        desc = item.findtext('description') or ''
        items.append({'title': title, 'link': link, 'published': pub, 'snippet': desc})
    return items


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: python crawler.py "query"')
        sys.exit(1)
    q = sys.argv[1]
    for it in fetch_google_news_rss(q):
        print(it['title'])
