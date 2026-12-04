"""Start the local browser application; bind only to loopback."""
import os
import threading
import webbrowser
from waitress import create_server
from app.server import app, try_auto_connect


def main():
    port = int(os.environ.get('FORM_APP_PORT', '8765'))
    if not 1024 <= port <= 65535: raise SystemExit('FORM_APP_PORT должен быть от 1024 до 65535')
    server = create_server(app, host='127.0.0.1', port=port, threads=4)
    try:
        try_auto_connect()
        print('Откройте http://127.0.0.1:%s/ (Ctrl+C для остановки)' % port, flush=True)
        threading.Timer(1.0, lambda: webbrowser.open('http://127.0.0.1:%s/' % port)).start()
        try: server.run()
        except KeyboardInterrupt: pass
    finally:
        server.close()


if __name__ == '__main__': main()
