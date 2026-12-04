"""Build a PostgreSQL report query with untruncated Excel headings."""
import json
from psycopg import sql

def build(config):
    headers=['Дата и время']
    expressions=[sql.SQL('r.created_at')]
    for field in config['fields']:
        kind=field['type']
        if kind=='display': continue
        value=sql.SQL('(SELECT a.value_json::jsonb FROM form_answers a WHERE a.response_id=r.id AND a.field_id={})').format(sql.Literal(field['id']))
        scalar=sql.SQL('({} #>> \'{{}}\')').format(value)
        if kind in {'choice','scale','dropdown','multi_choice','yes_no'}:
            for opt in (['Да','Нет'] if kind=='yes_no' else field['options']):
                condition=sql.SQL('{} ? {}').format(value,sql.Literal(opt)) if kind=='multi_choice' else sql.SQL('{} = {}').format(scalar,sql.Literal(opt))
                expressions.append(sql.SQL('CASE WHEN {} THEN 1 END').format(condition))
                headers.append(field['label']+'\n'+opt)
        elif kind=='rating':
            for item in field['items']:
                expressions.append(sql.SQL('{} ->> {}').format(value,sql.Literal(item)))
                headers.append(field['label']+'\n'+item)
        else:
            expressions.append(scalar);headers.append(field['label'])
    columns=[sql.SQL('{} AS {}').format(expr,sql.Identifier('column_'+str(i+1))) for i,expr in enumerate(expressions)]
    query=sql.SQL("SELECT {} FROM form_responses r WHERE substring(r.created_at,1,4)='{{year}}' ORDER BY r.id").format(sql.SQL(',\n').join(columns)).as_string()
    return '-- FORM_HEADERS '+json.dumps(headers,ensure_ascii=False,separators=(',',':'))+'\n'+query


def headers_from_query(query, actual):
    first=query.split('\n',1)[0]
    if not first.startswith('-- FORM_HEADERS '): return actual
    try: headers=json.loads(first[len('-- FORM_HEADERS '):])
    except (ValueError,TypeError) as exc: raise ValueError('Некорректные заголовки SQL-генератора') from exc
    if not isinstance(headers,list) or len(headers)!=len(actual) or any(not isinstance(x,str) or len(x)>32767 for x in headers):
        raise ValueError('Заголовки SQL-генератора не соответствуют результату')
    return headers
