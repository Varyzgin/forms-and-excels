import json
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from app import server
from app.model import validate_config, validate_values

class ApplicationTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.parent=Path(self.tmp.name); self.root=self.parent/'clone'; self.root.mkdir()
        (self.root/'examples').mkdir(); (self.root/'app').mkdir(); (self.root/'app/default_settings.json').write_text('{}')
        self.form={'title':'Форма','fields':[{'id':'name','type':'text','label':'Имя','required':True},{'id':'city','type':'scale','label':'Место','required':True,'options':['Село','Город']}]}
        (self.root/'app/default_form.json').write_text(json.dumps(self.form),encoding='utf-8')
        self.patches=[patch.object(server,'ROOT',self.root),patch.object(server,'LOCAL',self.root/'.local'),patch.object(server,'SETTINGS',self.root/'.local/settings.json')]
        for p in self.patches:p.start()
        server.state.update(password=None,ready=False);self.client=server.app.test_client();self.headers={'X-Local-Token':server.TOKEN}
        self.connection={'project_name':'test','example':'custom','mode':'local','host':'127.0.0.1','port':'5432','database':'forms','user':'forms','sslmode':'disable','password':'secret'}
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()
    @contextmanager
    def fake_connection(self,*args): yield object()
    def test_setup_form_generator_and_xlsx(self):
        with patch.object(server.repository,'connect',self.fake_connection),patch.object(server.repository,'ensure_schema'),patch.object(server.repository,'save',return_value=9),patch.object(server.repository,'query_readonly',return_value=(['Вопрос\nОтвет'],[('=1+1',)])):
            self.assertEqual(self.client.post('/api/connect',json=self.connection,headers=self.headers).status_code,200)
            saved=json.loads(server.SETTINGS.read_text());self.assertEqual(saved['postgres']['password'],'secret')
            self.assertEqual(self.client.post('/api/responses',json={'name':'Аня','city':'Село'},headers=self.headers).json['id'],9)
            self.assertEqual(self.client.post('/api/responses',json={'name':'','city':'Село'},headers=self.headers).status_code,400)
            self.assertEqual(self.client.post('/api/generators',json={'name':'report','sql':'SELECT 1'},headers=self.headers).status_code,200)
            result=self.client.post('/api/generators/report/run',json={'year':'2026'},headers=self.headers).json
            path=self.parent/'test'/'reports'/result['file'];sheet=load_workbook(path).active
            self.assertEqual(sheet['A1'].value,'Вопрос\nОтвет');self.assertEqual(sheet['A2'].value,'=1+1');self.assertEqual(sheet['A2'].data_type,'s')
            self.assertEqual(self.client.post('/api/generators',json={'name':'report','sql':'SELECT 2'},headers=self.headers).status_code,409)
    def test_reuse_does_not_replace_form_and_checks_database(self):
        work=self.parent/'test';work.mkdir();(work/'form.json').write_text(json.dumps(self.form),encoding='utf-8');(work/'sentinel').write_text('keep')
        with patch.object(server.repository,'connect',self.fake_connection),patch.object(server.repository,'ensure_schema'),patch.object(server.repository,'verify_existing') as verify:
            self.assertEqual(self.client.post('/api/connect',json=self.connection,headers=self.headers).status_code,200);verify.assert_called_once();self.assertEqual((work/'sentinel').read_text(),'keep')
    def test_example_queries_are_not_created_until_requested(self):
        example=self.root/'examples'/'sample';(example/'configs').mkdir(parents=True);(example/'queries').mkdir()
        (example/'example.json').write_text(json.dumps({'title':'Пример','project_name':'sample'}),encoding='utf-8')
        (example/'configs'/'config.json').write_text(json.dumps(self.form),encoding='utf-8')
        (example/'queries'/'journal.sql').write_text('SELECT 1',encoding='utf-8')
        self.connection['example']='sample'
        with patch.object(server.repository,'connect',self.fake_connection),patch.object(server.repository,'ensure_schema'):
            self.assertEqual(self.client.post('/api/connect',json=self.connection,headers=self.headers).status_code,200)
            self.assertEqual(self.client.get('/api/generators').json,[])
            self.assertEqual(self.client.get('/api/example-queries').json,[{'name':'journal','sql':'SELECT 1'}])
            path=self.parent/'sample'/'generators'/'queries'/'journal.sql'
            self.assertFalse(path.exists())
            self.assertEqual(self.client.post('/api/generators',json={'name':'journal','sql':'SELECT 1'},headers=self.headers).status_code,200)
            self.assertEqual(path.read_text(encoding='utf-8'),'SELECT 1')
    def test_instance_endpoint_identifies_this_checkout(self):
        response=self.client.get('/api/instance')
        self.assertEqual(response.json,{'application':'forms-and-excels','instance':server.INSTANCE_ID})
    def test_token_and_external_password(self):
        self.assertEqual(self.client.post('/api/connect',json=self.connection).status_code,403)
        self.connection.update(mode='external',host='db.example')
        with patch.object(server.repository,'connect',self.fake_connection),patch.object(server.repository,'ensure_schema'):
            self.assertEqual(self.client.post('/api/connect',json=self.connection,headers=self.headers).status_code,200)
            self.assertNotIn('password',json.loads(server.SETTINGS.read_text())['postgres'])
    def test_reuse_rejects_mismatched_database_without_touching_files(self):
        work=self.parent/'test';work.mkdir();formfile=work/'form.json';formfile.write_text(json.dumps(self.form),encoding='utf-8');before=formfile.read_bytes();(work/'sentinel').write_text('keep')
        with patch.object(server.repository,'connect',self.fake_connection),patch.object(server.repository,'ensure_schema'),patch.object(server.repository,'verify_existing',side_effect=ValueError('Несовместимая конфигурация')):
            response=self.client.post('/api/connect',json=self.connection,headers=self.headers)
            self.assertEqual(response.status_code,400);self.assertEqual(formfile.read_bytes(),before);self.assertEqual((work/'sentinel').read_text(),'keep');self.assertFalse(server.SETTINGS.exists())
    def test_field_types_and_validation(self):
        fields=[{'id':'many','label':'Выбор','type':'multi_choice','required':True,'options':['А','Б']},{'id':'rating','label':'Оценка','type':'rating','required':True,'options':['Да','Нет'],'items':['Сервис','Удобство']},{'id':'dates','label':'Даты','type':'date_range','required':True}]
        cfg=validate_config({'fields':fields})
        self.assertFalse(validate_values(cfg,{'many':['А','Б'],'rating':{'Сервис':'Да','Удобство':'Нет'},'dates':'2026-01-01/2026-01-31'}))
        bad=validate_values(cfg,{'many':['А','А'],'rating':{'Сервис':'Да'},'dates':'2026-02-01/2026-01-01'})
        self.assertEqual(set(bad),{'many','rating','dates'})
    def test_invalid_choice_and_inn(self):
        self.assertIn('city',validate_values(self.form,{'name':'A','city':'X'}))
        form={'fields':[{'id':'inn','label':'ИНН','type':'inn','required':True}]};validate_config(form)
        self.assertFalse(validate_values(form,{'inn':'7707083893'}));self.assertIn('inn',validate_values(form,{'inn':'1234567890'}))

if __name__=='__main__':unittest.main()
