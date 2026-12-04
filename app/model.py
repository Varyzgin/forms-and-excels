"""Form configuration and answer validation, independent of UI and storage."""
import datetime
import re
from urllib.parse import urlparse

TYPES = {'text','long_text','number','integer','email','phone','inn','url','choice','multi_choice','dropdown','display','date','date_range','datetime','scale','rating','yes_no'}
CHOICES = {'choice','multi_choice','dropdown','scale','rating'}


def validate_config(config):
    if not isinstance(config, dict) or not isinstance(config.get('fields'), list):
        raise ValueError('Нужен массив fields')
    seen = set()
    for field in config['fields']:
        if not isinstance(field, dict):
            raise ValueError('Поле должно быть объектом')
        key, kind = field.get('id'), field.get('type')
        if not isinstance(key, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,29}', key) or key in seen:
            raise ValueError('Некорректный или повторный id поля')
        seen.add(key)
        if kind not in TYPES or not isinstance(field.get('required'), bool) or not isinstance(field.get('label'), str) or not field['label'].strip():
            raise ValueError('Некорректные тип, label или required: ' + key)
        if kind in CHOICES:
            options = field.get('options')
            if not isinstance(options,list) or len(options)<2 or any(not isinstance(x,str) or not x.strip() for x in options) or len(set(options)) != len(options):
                raise ValueError('Нужны неповторяющиеся варианты options: ' + key)
        if kind == 'rating':
            items=field.get('items')
            if not isinstance(items,list) or not items or any(not isinstance(x,str) or not x.strip() for x in items) or len(set(items))!=len(items):
                raise ValueError('Нужны неповторяющиеся параметры items: ' + key)
    return config


def validate_values(config, values):
    if not isinstance(values, dict): raise ValueError('Ответы должны быть объектом')
    errors = {}
    fields = {f['id']:f for f in config['fields'] if f['type']!='display'}
    if set(values)-set(fields): raise ValueError('Неизвестные поля ответа')
    for key, f in fields.items():
        v = values.get(key, '')
        kind = f['type']
        if v is None or (isinstance(v,str) and not v.strip()) or v == []:
            if f['required']: errors[key]='Заполните поле'
            continue
        if kind == 'rating':
            if not isinstance(v,dict) or set(v)-set(f['items']) or any((f['required'] and not v.get(i)) or (v.get(i) and v[i] not in f['options']) for i in f['items']): errors[key]='Проверьте оценки'
            continue
        if kind == 'multi_choice':
            if not isinstance(v,list) or any(not isinstance(x,str) or x not in f['options'] for x in v) or len(set(v))!=len(v): errors[key]='Проверьте варианты'
            continue
        if not isinstance(v,str): errors[key]='Неверный формат'; continue
        if kind in {'choice','dropdown','scale'} and v not in f['options']: errors[key]='Выберите вариант'
        elif kind=='yes_no' and v not in ('Да','Нет'): errors[key]='Выберите Да или Нет'
        elif kind=='integer' and not re.fullmatch(r'[+-]?\d+',v): errors[key]='Нужно целое число'
        elif kind=='number' and not re.fullmatch(r'[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)',v): errors[key]='Нужно число'
        elif kind=='email' and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v): errors[key]='Неверная почта'
        elif kind=='phone' and (not re.fullmatch(r'\+?[0-9 ()-]{5,30}',v) or len(re.findall(r'\d',v))<5): errors[key]='Неверный телефон'
        elif kind=='url':
            try:
                if urlparse(v).scheme not in ('http','https') or not urlparse(v).netloc: errors[key]='Нужна ссылка http или https'
            except ValueError: errors[key]='Неверная ссылка'
        elif kind=='inn' and (not re.fullmatch(r'\d{10}',v) or sum(int(v[i])*w for i,w in enumerate((2,4,10,3,5,9,4,6,8)))%11%10 != int(v[-1])): errors[key]='Неверный ИНН организации'
        elif kind in {'date','datetime','date_range'}:
            try:
                if kind=='date': datetime.date.fromisoformat(v)
                elif kind=='datetime': datetime.datetime.strptime(v,'%Y-%m-%d %H:%M')
                else:
                    parts=v.split('/'); start,end=(datetime.date.fromisoformat(x) for x in parts)
                    if start>end: raise ValueError()
            except (ValueError,TypeError): errors[key]='Неверная дата или диапазон'
    return errors
