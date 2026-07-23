import os
import sys
from extractor import extract_artist
from builder import build_site

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def main():
    if len(sys.argv) < 2:
        print('Usage: python build_site.py --new "Artist Name"')
        sys.exit(1)

    args = sys.argv[1:]
    stars_dir = os.path.join(ROOT, 'stars')
    out_dir = os.path.join(ROOT, 'site_output')
    templates_dir = os.path.join(ROOT, 'templates')

    # support: --new "Artist Name"  or --update
    if args[0] == '--new' and len(args) >= 2:
        name = args[1]
        print('Extracting', name)
        extract_artist(name, stars_dir)
    elif args[0] == '--update':
        # re-run extractor for all existing artists in stars_dir to refresh their data
        print('Updating all artist data from stars folder...')
        try:
            entries = sorted(os.listdir(stars_dir))
            if not entries:
                print('No artists to update.')
            else:
                # run extract_artist in parallel using threads to share rate-limiter
                import concurrent.futures

                def _display_name(slug):
                    return slug.replace('_', ' ')

                slugs = [e for e in entries if e and not e.startswith('.')]
                names = [_display_name(s) for s in slugs]
                tasks = [(n, stars_dir) for n in names]
                max_workers = min(8, max(1, len(tasks)))
                print('Refreshing (concurrency=%d): %s' % (max_workers, ', '.join(names)))
                errors = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
                    future_to_task = {ex.submit(extract_artist, t[0], t[1]): t for t in tasks}
                    for fut in concurrent.futures.as_completed(future_to_task):
                        task = future_to_task[fut]
                        try:
                            res = fut.result()
                            print('Updated:', task[0])
                        except Exception as e:
                            errors.append((task[0], str(e)))
                            print('Error updating', task[0], ':', e)
                if errors:
                    print('Some updates failed:', errors)
        except FileNotFoundError:
            print('No stars directory found; nothing to update.')

    print('Building site...')
    build_site(stars_dir, out_dir, templates_dir)
    print('Done. Open', os.path.join(out_dir, 'main_html', 'kpop_stars.html'))


if __name__ == '__main__':
    main()
