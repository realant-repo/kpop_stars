import os
import json
import re
from http_utils import get as http_get
from urllib.parse import quote, quote_plus
from crawler import fetch_google_news_rss
from summarizer import summarize_url, textrank_summary


def slug(name: str) -> str:
    return name.replace(' ', '_')


def fetch_wikipedia_summary(title: str, lang: str = 'ko') -> dict:
    # Uses the Wikipedia REST summary endpoint (no API key)
    url = f'https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quote(title)}'
    try:
        r = http_get(url, headers={'User-Agent': 'kpop-site-generator/1.0'}, timeout=8)
        if r.status_code != 200:
            return {}
        return r.json()
    except Exception:
        return {}


def extract_artist(name: str, out_dir: str, langs=('ko', 'en')) -> dict:
    s = slug(name)
    artist_dir = os.path.join(out_dir, s)
    os.makedirs(artist_dir, exist_ok=True)
    data = {'name': name, 'sources': {}, 'images': [], 'lang': {}, 'review': ''}

    for l in langs:
        try:
            summary = fetch_wikipedia_summary(name, lang=l)
        except Exception:
            summary = {}
        if summary:
            data['lang'][l] = {
                'title': summary.get('title'),
                'description': summary.get('description'),
                'extract': summary.get('extract'),
                'content_urls': summary.get('content_urls', {}),
            }
            # Collect a thumbnail if present
            thumb = summary.get('thumbnail', {}).get('source')
            if thumb and thumb not in data['images']:
                data['images'].append(thumb)
            # record the source
            if summary.get('content_urls', {}).get('desktop'):
                data['sources'][l] = summary['content_urls']['desktop'].get('page')

    # Compose helpful external search links (news, video, social)
    query = quote_plus(name)
    data['links'] = {
        'google_news': f'https://www.google.com/search?q={query}&tbm=nws',
        'naver_news': f'https://search.naver.com/search.naver?where=news&query={query}',
        'youtube_search': f'https://www.youtube.com/results?search_query={query}',
        'twitter_search': f'https://twitter.com/search?q={query}',
        'instagram_search': f'https://www.instagram.com/explore/tags/{quote(name.replace(" ",""))}/',
        'spotify_search': f'https://open.spotify.com/search/{quote_plus(name)}',
    }

    # We avoid hosting or directly displaying copyrighted photos and videos.
    data['photos'] = []
    data['videos'] = []
    data['songs'] = []
    data['media_links'] = {
        'official_instagram': f'https://www.instagram.com/explore/tags/{quote(name.replace(" ",""))}/',
        'google_images': f'https://www.google.com/search?tbm=isch&q={query}',
        'youtube_search': f'https://www.youtube.com/results?search_query={query}',
        'spotify_search': f'https://open.spotify.com/search/{quote_plus(name)}',
        'wikipedia': f'https://en.wikipedia.org/wiki/{quote_plus(name)}',
    }

    # If official page is present in sources, include it
    for l, url in data.get('sources', {}).items():
        if url and ('official' in url or 'www' in url):
            data['links']['official_'+l] = url

    # Fetch recent news items (titles + links) via Google News RSS
    # To avoid copyright issues, store only headline metadata and source link (no article body or full snippets).
    try:
        raw_news = fetch_google_news_rss(name, max_items=6)
    except Exception:
        raw_news = []

    safe_news = []
    for it in raw_news:
        link = it.get('link','')
        # derive domain as source attribution
        source = ''
        try:
            from urllib.parse import urlparse
            p = urlparse(link)
            source = p.netloc
        except Exception:
            source = ''
        safe_news.append({
            'title': it.get('title',''),
            'link': link,
            'published': it.get('published',''),
            'source': source,
        })

    data['news'] = safe_news

    # Optionally generate short transform summaries (<=300 chars)
    # We store these under `news_summaries` and include attribution. Summaries are generated,
    # not copied verbatim from source. If summary generation fails, field remains empty.
    summaries = []
    for n in safe_news:
        url = n.get('link')
        if not url:
            continue
        # attempt summarization with a couple retries to handle transient failures
        s = ''
        for attempt in range(3):
            try:
                s = summarize_url(url, max_chars=280)
                if s:
                    break
            except Exception:
                s = ''
        if s:
            summaries.append({'title': n.get('title',''), 'summary': s, 'link': url, 'source': n.get('source',''), 'published': n.get('published','')})
    data['news_summaries'] = summaries

    # Add a short, original review-style commentary based on the artist summary
    bio_text = ''
    if data['lang'].get('ko'):
        bio_text = data['lang']['ko'].get('extract','')
    elif data['lang'].get('en'):
        bio_text = data['lang']['en'].get('extract','')

    if bio_text:
        data['review'] = generate_review_text(name, bio_text)
    else:
        data['review'] = ''

    # Save JSON
    with open(os.path.join(artist_dir, 'data.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Note: we do not embed or download copyrighted full media here.
    return data


def generate_review_text(name: str, text: str, max_chars: int = 320) -> str:
    text = text or ''
    if not text:
        return ''

    bio_summary = ''
    try:
        bio_summary = textrank_summary(text, max_chars=180)
    except Exception:
        bio_summary = text.strip().replace('\n', ' ')[:180]

    review = (
        f"{name} remains a compelling presence in the K-pop landscape. "
        f"{bio_summary} "
        "Their music, style, and public image make them a strong choice for both new listeners and dedicated fans."
    )
    return review[:max_chars]


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 3:
        print('Usage: python extractor.py "Artist Name" out_dir [langs(comma)]')
        sys.exit(1)
    name = sys.argv[1]
    out = sys.argv[2]
    langs = ('ko','en')
    if len(sys.argv) > 3:
        langs = tuple(sys.argv[3].split(','))
    print('Extracting', name)
    print(extract_artist(name, out, langs=langs))
