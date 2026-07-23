import os
import json
import shutil
from jinja2 import Environment, FileSystemLoader, select_autoescape
import re
from email.utils import parsedate_to_datetime
from dateutil import parser as date_parser
import htmlmin
from csscompressor import compress as compress_css


def load_artists(stars_dir):
    artists = []
    if not os.path.isdir(stars_dir):
        return artists
    for name in sorted(os.listdir(stars_dir)):
        artist_dir = os.path.join(stars_dir, name)
        data_file = os.path.join(artist_dir, 'data.json')
        if os.path.isfile(data_file):
            with open(data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            data['_slug'] = name
            data['_dir'] = artist_dir
            artists.append(data)
    return artists


def build_site(stars_dir, out_dir, templates_dir):
    env = Environment(
        loader=FileSystemLoader(templates_dir),
        autoescape=select_autoescape(['html'])
    )

    artists = load_artists(stars_dir)

    # Parse and sort news items for each artist by published datetime (newest first)
    for a in artists:
        # helper to parse published using dateutil for robust parsing
        def _parse_pub(p):
            if not p:
                return None
            try:
                # dateutil handles many formats robustly
                return date_parser.parse(p)
            except Exception:
                try:
                    return parsedate_to_datetime(p)
                except Exception:
                    return None

        if isinstance(a.get('news'), list):
            for item in a['news']:
                item['_pub_dt'] = _parse_pub(item.get('published'))
            a['news'].sort(key=lambda x: x.get('_pub_dt') or 0, reverse=True)

        if isinstance(a.get('news_summaries'), list):
            for item in a['news_summaries']:
                # ensure published present
                item['_pub_dt'] = _parse_pub(item.get('published'))
            a['news_summaries'].sort(key=lambda x: x.get('_pub_dt') or 0, reverse=True)

    # Ensure output dir
    os.makedirs(out_dir, exist_ok=True)

    # Copy static files (styles, placeholder) into out_dir/static
    static_src = os.path.join(os.path.dirname(templates_dir), 'static')
    static_dst = os.path.join(out_dir, 'static')
    os.makedirs(static_dst, exist_ok=True)
    if os.path.isdir(static_src):
        for fname in os.listdir(static_src):
            shutil.copy(os.path.join(static_src, fname), static_dst)

    # Cleanup legacy files in out_dir root (old single-file outputs) so main_html will be the only main file
    for fname in os.listdir(out_dir):
        path = os.path.join(out_dir, fname)
        # skip the directories we need
        if fname in ('static', 'main_html'):
            continue
        # remove old html/css/svg files at root
        if os.path.isfile(path) and os.path.splitext(fname)[1].lower() in ('.html', '.css', '.svg'):
            try:
                os.remove(path)
            except Exception:
                pass

    # Load ad snippets config (optional)
    ads_config = {}
    ads_file = os.path.join(os.path.dirname(templates_dir), 'ads.json')
    if os.path.isfile(ads_file):
        try:
            with open(ads_file, 'r', encoding='utf-8') as af:
                ads_config = json.load(af)
        except Exception:
            ads_config = {}

    # Prepare main_html directory that will contain only the single deployable index file
    main_html_dir = os.path.join(out_dir, 'main_html')
    os.makedirs(main_html_dir, exist_ok=True)

    # Read inline CSS to embed into the single deployable file (so it can be distributed alone)
    inline_css = ''
    css_path = os.path.join(static_dst, 'styles.css')
    if os.path.isfile(css_path):
        try:
            with open(css_path, 'r', encoding='utf-8') as cf:
                inline_css = cf.read()
        except Exception:
            inline_css = ''

    # Use library minifiers for stronger compression
    def minify_css(css_text):
        try:
            return compress_css(css_text)
        except Exception:
            # fallback: basic collapse
            css_text = re.sub(r'/\*.*?\*/', '', css_text, flags=re.S)
            css_text = re.sub(r'\s+', ' ', css_text)
            return css_text.strip()

    def minify_html(html_text):
        try:
            return htmlmin.minify(html_text, remove_comments=True, remove_empty_space=True)
        except Exception:
            html_text = re.sub(r'<!--.*?-->', '', html_text, flags=re.S)
            html_text = re.sub(r'>\s+<', '><', html_text)
            html_text = re.sub(r'\s{2,}', ' ', html_text)
            return html_text.strip()

    # minify inline css and overwrite static css with minified version for artist pages
    if inline_css:
        inline_css = minify_css(inline_css)
        try:
            with open(css_path, 'w', encoding='utf-8') as cf:
                cf.write(inline_css)
        except Exception:
            pass

    # Build index into main_html/kpop_stars.html
    tmpl = env.get_template('index.html')
    # link_prefix: from main_html to artist folders (../<slug>/index.html)
    index_html = tmpl.render(artists=artists, ad_top=ads_config.get('ad_top'), inline_css=inline_css, link_prefix='../')
    # minify index html and write
    try:
        index_html = minify_html(index_html)
    except Exception:
        pass
    main_index_path = os.path.join(main_html_dir, 'kpop_stars.html')
    with open(main_index_path, 'w', encoding='utf-8') as f:
        f.write(index_html)

    # remove any other files in main_html_dir except kpop_stars.html
    for fname in os.listdir(main_html_dir):
        if fname == 'kpop_stars.html':
            continue
        try:
            path = os.path.join(main_html_dir, fname)
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
        except Exception:
            pass

    # Build artist pages and media pages
    atmpl = env.get_template('artist.html')
    mtmpl = env.get_template('media.html')
    for a in artists:
        # create per-artist folder under out_dir
        artist_dir_out = os.path.join(out_dir, a['_slug'])
        os.makedirs(artist_dir_out, exist_ok=True)

        # write artist index as index.html inside artist folder
        artist_index = atmpl.render(artist=a, ad_header=ads_config.get('ad_header'))
        # minify artist page
        try:
            artist_index = minify_html(artist_index)
        except Exception:
            pass
        with open(os.path.join(artist_dir_out, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(artist_index)

        # media pages: photos, videos, songs inside artist folder
        for m in ('Photos', 'Videos', 'Songs'):
            mcontent = mtmpl.render(artist=a, media_type=m, ad_media=ads_config.get('ad_media'))
            mpage = os.path.join(artist_dir_out, f"{m.lower()}.html")
            try:
                mcontent = minify_html(mcontent)
            except Exception:
                pass
            with open(mpage, 'w', encoding='utf-8') as mf:
                mf.write(mcontent)

    return True

    return True


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 4:
        print('Usage: python builder.py stars_dir out_dir templates_dir')
        sys.exit(1)
    stars_dir = sys.argv[1]
    out_dir = sys.argv[2]
    templates_dir = sys.argv[3]
    build_site(stars_dir, out_dir, templates_dir)
