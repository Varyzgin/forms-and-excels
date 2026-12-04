"""Local-only browser application. No network listener outside loopback."""
import hashlib
import io
import json
import os
import re
import secrets
import threading
import psycopg
from pathlib import Path
from datetime import datetime
from flask import Flask, jsonify, render_template, request, send_file
from openpyxl import Workbook
from openpyxl.styles import Alignment
from . import repository, local_postgres
from .model import validate_config, validate_values
from .query_builder import build as build_query, headers_from_query

ROOT=Path(__file__).resolve().parent.parent
LOCAL=ROOT/'.local'
SETTINGS=LOCAL/'settings.json'
TOKEN=secrets.token_urlsafe(32)
INSTANCE_ID=hashlib.sha256(os.path.normcase(str(ROOT.resolve())).encode('utf-8')).hexdigest()
state={'password':None,'ready':False}
lock=threading.RLock()
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=2*1024*1024


def name_ok(name):
    return isinstance(name,str) and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,59}',name)) and not re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])',name,re.I)


def load_settings():
    return json.loads(SETTINGS.read_text(encoding='utf-8')) if SETTINGS.exists() else None


def project_path(settings):
    name=settings['project_name']
    if not name_ok(name): raise ValueError('Имя проекта: латинские буквы, цифры, дефис или подчёркивание')
    result=(ROOT.parent/name).resolve()
    if result == ROOT.resolve() or result.parent != ROOT.parent.resolve(): raise ValueError('Недопустимый путь проекта')
    return result


def load_form(settings):
    return validate_config(json.loads((project_path(settings)/'form.json').read_text(encoding='utf-8')))


def atomic_json(path, data):
    tmp=path.with_name(path.name+'.tmp')
    fd=os.open(str(tmp),os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as stream: stream.write(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    os.replace(tmp,path)
    if os.name!='nt': os.chmod(path,0o600)


def pg_settings(data):
    sslmode=data.get('sslmode','prefer')
    if sslmode not in ('disable','prefer','require','verify-ca','verify-full'): raise ValueError('Неверный режим TLS')
    port=int(data.get('port',5432))
    if not 1<=port<=65535: raise ValueError('Неверный порт')
    mode=data.get('mode','local')
    if mode not in ('managed','local','external'): raise ValueError('Неверный режим сервера')
    host=str(data.get('host','')).strip()
    if mode in ('local','managed') and host not in ('localhost','127.0.0.1','::1'): raise ValueError('Для локального режима укажите localhost или 127.0.0.1')
    out={'mode':mode,'host':host,'port':port,'database':str(data.get('database','')).strip(),'user':str(data.get('user','')).strip(),'sslmode':sslmode}
    if not all(out[k] for k in ('host','database','user')): raise ValueError('Укажите хост, базу и пользователя')
    return out


def try_auto_connect():
    settings=load_settings()
    if not settings: return False
    try:
        pg=settings['postgres']
        password=pg.get('password',os.environ.get('PGPASSWORD',''))
        if pg.get('mode')=='managed': local_postgres.prepare(project_path(settings),pg,password,allow_create=False)
        with repository.connect(pg,password) as conn: repository.ensure_schema(conn,create=False)
        state.update(password=password,ready=True)
        return True
    except Exception:
        state.update(password=None,ready=False)
        return False


def error_text(exc):
    # Database exception details can contain credentials or SQL; expose only generic message.
    if isinstance(exc,(ValueError,FileNotFoundError)): return str(exc)
    if isinstance(exc, psycopg.OperationalError): return 'Не удалось подключиться к PostgreSQL. Проверьте адрес, порт, сервер и учётные данные.'
    if isinstance(exc, psycopg.errors.ReadOnlySqlTransaction): return 'Запрос пытается изменить данные; генераторы работают только для чтения.'
    if isinstance(exc, psycopg.errors.InsufficientPrivilege): return 'Недостаточно прав PostgreSQL для операции.'
    if isinstance(exc, psycopg.Error): return 'Ошибка PostgreSQL (код ' + str(exc.sqlstate or 'неизвестен') + '). Проверьте запрос и схему базы.'
    return 'Ошибка базы или файлов. Проверьте подключение, права и состояние сервера.'


@app.before_request
def local_only():
    if request.host.split(':')[0] not in ('127.0.0.1','localhost'): return 'Неверный адрес',403
    if request.method not in ('GET','HEAD') and request.headers.get('X-Local-Token')!=TOKEN: return 'Неверный токен',403


@app.after_request
def headers(response):
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; script-src 'self'; base-uri 'none'; frame-ancestors 'none'"
    return response


@app.get('/')
def index(): return render_template('index.html',token=TOKEN)


@app.get('/api/instance')
def instance():
    return jsonify({'application':'forms-and-excels','instance':INSTANCE_ID})


@app.get('/api/state')
def get_state():
    settings=load_settings()
    examples=[]
    for path in sorted((ROOT/'examples').glob('*/example.json')):
        try:
            data=json.loads(path.read_text(encoding='utf-8'))
            if name_ok(path.parent.name) and (path.parent/'configs'/'config.json').is_file(): examples.append({'id':path.parent.name,'title':data['title'],'project_name':data['project_name']})
        except (ValueError,KeyError,OSError): continue
    result={'configured':bool(settings),'ready':state['ready'],'settings':settings,'examples':examples,'defaults':json.loads((ROOT/'app/default_settings.json').read_text(encoding='utf-8'))}
    if settings:
        result['active_example']=project_example(settings) or 'custom'
        try: result['form']=load_form(settings)
        except (OSError,ValueError): result['ready']=False
    return jsonify(result)


@app.post('/api/connect')
def setup():
    data=request.get_json(force=True)
    try:
        with lock:
            settings=load_settings()
            first_run = not settings
            choice = None
            if not settings:
                choice=data.get('example','custom')
                if choice=='custom':
                    name=data.get('project_name','');src=ROOT/'app/default_form.json'
                elif name_ok(choice):
                    example=ROOT/'examples'/choice
                    metadata=json.loads((example/'example.json').read_text(encoding='utf-8'))
                    name=metadata['project_name'];src=example/'configs/config.json'
                else: raise ValueError('Неверный пример')
                if not name_ok(name): raise ValueError('Имя проекта: латинские буквы, цифры, дефис или подчёркивание')
                settings={'project_name':name, 'example':choice, 'postgres':pg_settings(data)}
                work=project_path(settings); existing=work/'form.json'
                if existing.exists(): form=validate_config(json.loads(existing.read_text(encoding='utf-8')))
                else: form=validate_config(json.loads(src.read_text(encoding='utf-8-sig')))
            else:
                settings['postgres']=pg_settings(data)
                form=load_form(settings)
                work=project_path(settings)
            password=str(data.get('password',''))
            if settings['postgres']['mode']=='managed': password=local_postgres.application_password(work,password,allow_create=first_run)
            if settings['postgres']['mode'] in ('local','managed'): settings['postgres']['password']=password
            else: settings['postgres'].pop('password',None)
            if settings['postgres']['mode']=='managed': local_postgres.prepare(work, settings['postgres'], password, allow_create=first_run)
            with repository.connect_or_create_local(settings['postgres'],password) as conn:
                repository.ensure_schema(conn,create=first_run)
                if first_run and work.exists(): repository.verify_existing(conn,form)
            # Never overwrite existing project form or generator files.
            work.mkdir(parents=True,exist_ok=True)
            if not (work/'form.json').exists(): atomic_json(work/'form.json',form)
            queries=work/'generators'/'queries'
            queries.mkdir(parents=True,exist_ok=True)
            (work/'reports').mkdir(parents=True,exist_ok=True)
            LOCAL.mkdir(exist_ok=True)
            atomic_json(SETTINGS,settings)
            state.update(password=password,ready=True)
            return jsonify({'ok':True,'project':str(work)})
    except Exception as exc:
        state.update(ready=False,password=None)
        return jsonify({'error':error_text(exc)}),400


def current():
    settings=load_settings()
    if not settings or not state['ready'] or state['password'] is None: raise ValueError('Сначала подключитесь к базе')
    return settings,load_form(settings)


@app.get('/api/health')
def health():
    settings=load_settings()
    if not settings or state['password'] is None: return jsonify({'ready':False})
    try:
        with repository.connect(settings['postgres'],state['password']) as conn:
            repository.ensure_schema(conn,create=False)
        state['ready']=True
    except Exception:
        state['ready']=False
    return jsonify({'ready':state['ready']})


@app.put('/api/form')
def update_form():
    try:
        settings,_=current(); data=validate_config(request.get_json(force=True))
        atomic_json(project_path(settings)/'form.json',data)
        return jsonify({'ok':True})
    except Exception as exc: return jsonify({'error':error_text(exc)}),400


@app.post('/api/responses')
def save_response():
    try:
        settings,form=current(); values=request.get_json(force=True); errors=validate_values(form,values)
        if errors: return jsonify({'errors':errors}),400
        clean={f['id']:values.get(f['id'],'') for f in form['fields'] if f['type']!='display'}
        with repository.connect(settings['postgres'],state['password']) as conn:
            repository.ensure_schema(conn,create=False); rid=repository.save(conn,form,clean)
        return jsonify({'id':rid})
    except Exception as exc:
        state['ready']=False
        return jsonify({'error':error_text(exc)+' Сохранение не подтверждено; проверьте базу перед повтором.'}),400


@app.post('/api/query/build')
def build_form_query():
    try: _,form=current(); return jsonify({'sql':build_query(form)})
    except Exception as exc:return jsonify({'error':error_text(exc)}),400


def project_example(settings):
    choice=settings.get('example')
    if choice and choice!='custom' and name_ok(choice): return choice
    if choice=='custom': return None
    for path in (ROOT/'examples').glob('*/example.json'):
        try:
            metadata=json.loads(path.read_text(encoding='utf-8'))
            if metadata.get('project_name')==settings['project_name'] and name_ok(path.parent.name): return path.parent.name
        except (ValueError,OSError): continue
    return None


@app.get('/api/example-queries')
def example_queries():
    try:
        settings,_=current(); choice=project_example(settings);result=[]
        if choice:
            for path in sorted((ROOT/'examples'/choice/'queries').glob('*.sql')):
                if name_ok(path.stem):result.append({'name':path.stem,'sql':path.read_text(encoding='utf-8')})
        return jsonify(result)
    except Exception as exc:return jsonify({'error':error_text(exc)}),400


@app.route('/api/generators',methods=['GET','POST'])
def generators():
    try:
        settings,_=current(); path=project_path(settings)/'generators'/'queries'
        if request.method=='GET':return jsonify([p.stem for p in sorted(path.glob('*.sql')) if name_ok(p.stem)])
        data=request.get_json(force=True); name=data.get('name'); query=data.get('sql','')
        if not name_ok(name) or not isinstance(query,str) or not query.strip() or len(query)>100000: raise ValueError('Укажите допустимое имя и SQL')
        with (path/(name+'.sql')).open('x',encoding='utf-8') as f:f.write(query)
        return jsonify({'ok':True})
    except FileExistsError:return jsonify({'error':'Генератор с таким именем уже существует'}),409
    except Exception as exc:return jsonify({'error':error_text(exc)}),400


@app.post('/api/generators/<name>/run')
def run_generator(name):
    try:
        settings,_=current()
        if not name_ok(name): raise ValueError('Неверное имя')
        query=(project_path(settings)/'generators'/'queries'/(name+'.sql')).read_text(encoding='utf-8')
        year=request.get_json(force=True).get('year')
        with repository.connect(settings['postgres'],state['password']) as conn: headers,rows=repository.query_readonly(conn,query,year)
        headers=headers_from_query(query,headers)
        wb=Workbook(write_only=False); ws=wb.active; ws.title='Результат'
        for col, value in enumerate(headers,1):
            cell=ws.cell(1,col,str(value));cell.data_type='s';cell.alignment=Alignment(wrap_text=True)
        for row_idx,row in enumerate(rows,2):
            for col,value in enumerate(row,1):
                if value is not None:
                    text=str(value)
                    if len(text)>32767: raise ValueError('Значение превышает предел Excel: 32767 символов в ячейке.')
                    cell=ws.cell(row_idx,col,text);cell.data_type='s'
        filename=name+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.xlsx'
        dest=project_path(settings)/'reports'/filename
        with dest.open('xb') as f: wb.save(f)
        return jsonify({'file':filename})
    except Exception as exc:return jsonify({'error':error_text(exc)}),400


@app.get('/api/reports/<name>')
def download(name):
    try:
        settings,_=current()
        if not re.fullmatch(r'[A-Za-z0-9_-]+\.xlsx',name):raise ValueError('Неверное имя файла')
        return send_file(project_path(settings)/'reports'/name,as_attachment=True)
    except Exception as exc:return jsonify({'error':error_text(exc)}),400
