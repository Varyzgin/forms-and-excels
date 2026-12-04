"""Manage only a PostgreSQL cluster explicitly created for this application."""
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path
import psycopg
from psycopg import sql


def binary(name):
    found=shutil.which(name)
    if not found and shutil.which('pg_config'):
        try:
            bindir=subprocess.check_output([shutil.which('pg_config'),'--bindir'],text=True,timeout=10).strip()
            candidate=Path(bindir)/(name+('.exe' if os.name=='nt' else ''))
            if candidate.is_file(): found=str(candidate)
        except (OSError,subprocess.SubprocessError): pass
    if not found: raise ValueError('Не найдены initdb и pg_ctl. Установите PostgreSQL и добавьте его bin в PATH.')
    return found


def private_write(path, text):
    fd=os.open(str(path),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(text)


def run(command):
    try: subprocess.run(command,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
    except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc: raise ValueError('Не удалось подготовить или запустить локальный PostgreSQL; проверьте установку, порт и журнал сервера.') from exc


def application_password(work, requested, allow_create):
    work=Path(work); secret=work/'postgres-app.secret'; marker=work/'postgres-owner.json'; data=work/'postgres'
    if secret.exists():
        previous=secret.read_text(encoding='utf-8')
        if requested and requested!=previous: raise ValueError('Пароль не совпадает с сохранённым паролем локального проекта.')
        return previous
    if not allow_create or marker.exists() or data.exists(): raise ValueError('Не найден пароль принадлежащего приложению локального сервера.')
    work.mkdir(parents=True,exist_ok=True)
    password=requested or secrets.token_urlsafe(32)
    if '\n' in password or '\r' in password: raise ValueError('Пароль не должен содержать переносы строк.')
    private_write(secret,password)
    return password


def prepare(work, settings, password, allow_create):
    if settings['host'] not in ('127.0.0.1','localhost'): raise ValueError('Локальный сервер должен использовать 127.0.0.1 или localhost')
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,30}',settings['user']) or settings['user']=='postgres': raise ValueError('Имя пользователя локальной базы: строчные латинские буквы, цифры и _, кроме postgres')
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,30}',settings['database']) or settings['database']=='postgres': raise ValueError('Имя локальной базы: строчные латинские буквы, цифры и _, кроме postgres')
    if not password or '\n' in password or '\r' in password: raise ValueError('Для локальной базы укажите непустой пароль без переносов строк')
    initdb, pgctl=binary('initdb'),binary('pg_ctl')
    work=Path(work); data=work/'postgres'; marker=work/'postgres-owner.json'; secret=work/'postgres-admin.secret'; logfile=work/'postgres.log'
    expected={'database':settings['database'],'user':settings['user'],'port':settings['port']}
    if not marker.exists():
        if data.exists() or secret.exists() or not allow_create: raise ValueError('Существующая папка PostgreSQL не принадлежит приложению; инициализация остановлена.')
        work.mkdir(parents=True,exist_ok=True)
        admin=secrets.token_urlsafe(32)
        private_write(secret,admin)
        fd,pwfile=tempfile.mkstemp(prefix='pg-init-',dir=str(work));os.close(fd);os.chmod(pwfile,0o600)
        try:
            Path(pwfile).write_text(admin+'\n',encoding='utf-8')
            run([initdb,'-D',str(data),'--username=postgres','--auth-local=scram-sha-256','--auth-host=scram-sha-256','--encoding=UTF8','--locale=C','--pwfile='+pwfile])
            private_write(marker,json.dumps(expected))
        finally:
            try:os.unlink(pwfile)
            except FileNotFoundError:pass
    else:
        if not data.is_dir() or not secret.is_file(): raise ValueError('Локальное хранилище PostgreSQL неполное; восстановите его из копии.')
        if json.loads(marker.read_text(encoding='utf-8'))!=expected: raise ValueError('Параметры локальной базы не совпадают с её настройками; данные не изменены.')
    status=subprocess.run([pgctl,'-D',str(data),'status'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    if status.returncode!=0:
        run([pgctl,'-D',str(data),'-l',str(logfile),'-o','-h 127.0.0.1 -p '+str(settings['port']),'-w','start'])
    with psycopg.connect(host='127.0.0.1',port=settings['port'],user='postgres',dbname='postgres',password=secret.read_text(encoding='utf-8'),sslmode='disable',connect_timeout=5,autocommit=True) as conn:
        actual=Path(conn.execute("SELECT current_setting('data_directory')").fetchone()[0]).resolve()
        if actual!=data.resolve(): raise ValueError('На порту работает другой сервер PostgreSQL; настройки не изменены.')
        role=conn.execute('SELECT 1 FROM pg_roles WHERE rolname=%s',(settings['user'],)).fetchone()
        if not role: conn.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD {}').format(sql.Identifier(settings['user']),sql.Literal(password)))
        db=conn.execute('SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=%s',(settings['database'],)).fetchone()
        if db and db[0]!=settings['user']: raise ValueError('Существующая база принадлежит другому пользователю.')
        if not db: conn.execute(sql.SQL('CREATE DATABASE {} OWNER {}').format(sql.Identifier(settings['database']),sql.Identifier(settings['user'])))
