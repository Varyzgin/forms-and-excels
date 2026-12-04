"""Start the local browser application; bind only to loopback."""
import errno
import json
import os
import threading
import urllib.error
import urllib.request
import webbrowser
from waitress import create_server
from app.server import app, try_auto_connect, INSTANCE_ID


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def same_instance(port):
    url = 'http://127.0.0.1:%s/api/instance' % port
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(url, timeout=1) as response:
            data = json.loads(response.read(4096).decode('utf-8'))
        return data == {'application':'forms-and-excels','instance':INSTANCE_ID}
    except (OSError, ValueError, UnicodeError, urllib.error.URLError):
        return False


def main():
    try: port = int(os.environ.get('FORM_APP_PORT', '8765'))
    except ValueError: raise SystemExit('FORM_APP_PORT должен быть числом от 1024 до 65535')
    if not 1024 <= port <= 65535: raise SystemExit('FORM_APP_PORT должен быть от 1024 до 65535')
    url = 'http://127.0.0.1:%s/' % port
    try:
        server = create_server(app, host='127.0.0.1', port=port, threads=4)
    except OSError as exc:
        if exc.errno not in (errno.EADDRINUSE, 10048): raise
        if same_instance(port):
            print('Приложение уже запущено: ' + url, flush=True)
            webbrowser.open(url)
            return 0
        print('Порт %s занят другим процессом или предыдущей версией приложения.' % port, flush=True)
        print('Закройте процесс или задайте другой порт через FORM_APP_PORT.', flush=True)
        return 1
    try:
        try_auto_connect()
        print('Откройте ' + url + ' (Ctrl+C для остановки)', flush=True)
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        try: server.run()
        except KeyboardInterrupt: pass
    finally:
        server.close()
    return 0


if __name__ == '__main__': raise SystemExit(main())
