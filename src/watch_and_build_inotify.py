import os
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
STARS = os.path.join(ROOT, 'stars')
CMD = ['python3', os.path.join(os.path.dirname(__file__), 'build_site.py')]


class StarsHandler(FileSystemEventHandler):
    def on_any_event(self, event):
        # trigger build on any change
        try:
            print('Change detected:', event.src_path)
            subprocess.run(CMD + ['--new', ''], check=False)
        except Exception as e:
            print('Build failed:', e)


def main():
    os.makedirs(STARS, exist_ok=True)
    event_handler = StarsHandler()
    observer = Observer()
    observer.schedule(event_handler, STARS, recursive=True)
    observer.start()
    print('Watching', STARS)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == '__main__':
    main()
