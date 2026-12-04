"""Create the application virtual environment and install pinned dependencies."""
import hashlib
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / '.venv'
PYTHON = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
STAMP = ENV / '.requirements.sha256'


def main():
    if sys.version_info < (3, 9): raise SystemExit('Требуется Python 3.9 или новее')
    if not PYTHON.is_file():
        print('Создаётся окружение Python…', flush=True)
        venv.EnvBuilder(with_pip=True).create(str(ENV))
    digest = hashlib.sha256((ROOT / 'requirements.txt').read_bytes()).hexdigest()
    if not STAMP.is_file() or STAMP.read_text(encoding='ascii').strip() != digest:
        print('Устанавливаются зависимости…', flush=True)
        subprocess.run([str(PYTHON), '-m', 'pip', 'install', '-r', str(ROOT/'requirements.txt')], check=True)
        STAMP.write_text(digest+'\n', encoding='ascii')
    try: return subprocess.call([str(PYTHON), str(ROOT/'run.py')], cwd=str(ROOT))
    except KeyboardInterrupt: return 130


if __name__ == '__main__': raise SystemExit(main())
