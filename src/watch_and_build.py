import os
import time
import subprocess

"""
Simple polling watcher: monitors the `stars` directory for new subfolders (artists)
and triggers `python3 build_site.py` when a change is detected.

Run: python3 watch_and_build.py
"""

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
STARS = os.path.join(ROOT, 'stars')
CMD = ['python3', os.path.join(os.path.dirname(__file__), 'build_site.py')]


def snapshot(dirpath):
    try:
        return set(os.listdir(dirpath))
    except FileNotFoundError:
        return set()


def main(poll_interval=10):
    prev = snapshot(STARS)
    print('Watching', STARS)
    while True:
        time.sleep(poll_interval)
        curr = snapshot(STARS)
        if curr != prev:
            added = curr - prev
            removed = prev - curr
            print('Change detected. Added:', added, 'Removed:', removed)
            # trigger build (no args -> build from existing data)
            try:
                subprocess.run(CMD + ['--new', ''], check=False)
            except Exception as e:
                print('Build error:', e)
            prev = curr


if __name__ == '__main__':
    main()
