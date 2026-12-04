"""Run explicitly with FORMS_TEST_POSTGRES_BIN set; creates and stops a disposable cluster."""
import json
import os
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from app import server

BIN=os.environ.get('FORMS_TEST_POSTGRES_BIN')

@unittest.skipUnless(BIN,'Set FORMS_TEST_POSTGRES_BIN to a PostgreSQL bin directory')
class PostgreSQLIntegration(unittest.TestCase):
    def test_complete_cycle(self):
        previous=os.environ.get('PATH','');os.environ['PATH']=BIN+os.pathsep+previous
        with tempfile.TemporaryDirectory(prefix='forms-pg-test-') as tmp:
            parent=Path(tmp);root=parent/'clone';root.mkdir();shutil.copytree(Path(__file__).resolve().parents[1]/'examples',root/'examples');(root/'app').mkdir()
            (root/'app/default_form.json').write_text('{"title":"Test","fields":[]}',encoding='utf-8')
            sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
            settings={'project_name':'integration','example':'statistics','mode':'managed','host':'127.0.0.1','port':str(port),'database':'forms','user':'forms','sslmode':'disable','password':''}
            patches=[patch.object(server,'ROOT',root),patch.object(server,'LOCAL',root/'.local'),patch.object(server,'SETTINGS',root/'.local/settings.json')]
            for p in patches:p.start()
            client=server.app.test_client();headers={'X-Local-Token':server.TOKEN};server.state.update(password=None,ready=False)
            try:
                resp=client.post('/api/connect',json=settings,headers=headers)
                self.assertEqual(resp.status_code,200,resp.get_data(as_text=True))
                actual_settings=json.loads((root/'.local/settings.json').read_text(encoding='utf-8'));self.assertGreater(len(actual_settings['postgres']['password']),20)
                values={'department':'1','code':'ABC','history':'11','residence':'Село','age':'До месяца','condition':'Тяжелое','admission':'3 дня','outcome':'Улучшение','bed_days':'5','note':'Тест'}
                resp=client.post('/api/responses',json=values,headers=headers);self.assertEqual(resp.status_code,200,resp.get_data(as_text=True))
                self.assertEqual(client.get('/api/generators').json,[])
                examples=client.get('/api/example-queries').json
                self.assertEqual({x['name'] for x in examples},{'journal','statistics'})
                self.assertEqual(client.get('/api/generators').json,[])
                for example in examples:
                    self.assertEqual(client.post('/api/generators',json=example,headers=headers).status_code,200)
                resp=client.post('/api/generators/journal/run',json={'year':str(__import__('datetime').datetime.now().year)},headers=headers);self.assertEqual(resp.status_code,200,resp.get_data(as_text=True))
                output=parent/'statistics-data'/'reports'/resp.json['file'];sheet=load_workbook(output).active
                self.assertEqual(sheet.max_column,36);self.assertEqual(sheet['E2'].value,'1');self.assertEqual(sheet['AE2'].value,'5.0')
                generated=client.post('/api/query/build',json={},headers=headers);self.assertEqual(generated.status_code,200)
                self.assertEqual(client.post('/api/generators',json={'name':'automatic','sql':generated.json['sql']},headers=headers).status_code,200)
                response=client.post('/api/generators/automatic/run',json={'year':str(__import__('datetime').datetime.now().year)},headers=headers);self.assertEqual(response.status_code,200,response.get_data(as_text=True))
                result=load_workbook(parent/'statistics-data'/'reports'/response.json['file']).active
                labels=[cell.value for cell in result[1]]
                self.assertIn('Состояние при поступлении\nСредней тяжести',labels)
                with patch.object(server,'error_text',lambda exc:str(exc)):
                    stats=client.post('/api/generators/statistics/run',json={'year':str(__import__('datetime').datetime.now().year)},headers=headers)
                self.assertEqual(stats.status_code,200,stats.get_data(as_text=True))
                summary=load_workbook(parent/'statistics-data'/'reports'/stats.json['file']).active
                self.assertEqual(summary['A2'].value,'1');self.assertEqual(summary['B2'].value,'ABC')
                self.assertEqual(client.post('/api/generators',json={'name':'blocked','sql':'DELETE FROM form_responses RETURNING id'},headers=headers).status_code,200)
                self.assertEqual(client.post('/api/generators/blocked/run',json={'year':'2026'},headers=headers).status_code,400)
                self.assertEqual(client.post('/api/generators',json={'name':'stacked','sql':'SET TRANSACTION READ WRITE; DELETE FROM form_responses RETURNING id'},headers=headers).status_code,200)
                self.assertEqual(client.post('/api/generators/stacked/run',json={'year':'2026'},headers=headers).status_code,400)
                import psycopg
                pg=actual_settings['postgres']
                admin_secret=(parent/'statistics-data'/'postgres-admin.secret').read_text(encoding='utf-8')
                with psycopg.connect(host='127.0.0.1',port=port,user='postgres',dbname='postgres',password=admin_secret,sslmode='disable',autocommit=True) as admin:
                    admin.execute("CREATE ROLE limited LOGIN CREATEDB PASSWORD 'test-only-password'")
                created=server.repository.connect_or_create_local({'mode':'local','host':'127.0.0.1','port':port,'database':'new_for_limited','user':'limited','sslmode':'disable'},'test-only-password')
                with created:
                    self.assertEqual(created.execute('SELECT current_user, current_database()').fetchone(),('limited','new_for_limited'))
                no_privilege=dict(pg,mode='local',database='cannot_create')
                with self.assertRaisesRegex(ValueError,'CREATEDB'):server.repository.connect_or_create_local(no_privilege,pg['password'])

                with psycopg.connect(host=pg['host'],port=pg['port'],dbname=pg['database'],user=pg['user'],password=pg['password']) as conn:
                    conn.execute('ALTER TABLE form_responses ALTER COLUMN created_at DROP NOT NULL')
                self.assertFalse(client.get('/api/health').json['ready'])
                with psycopg.connect(host=pg['host'],port=pg['port'],dbname=pg['database'],user=pg['user'],password=pg['password']) as conn:
                    conn.execute('ALTER TABLE form_responses ALTER COLUMN created_at SET NOT NULL')
                server.state.update(password=None,ready=False);self.assertTrue(server.try_auto_connect())
            finally:
                data=parent/'statistics-data'/'postgres'
                if data.exists():subprocess.run([str(Path(BIN)/'pg_ctl'),'-D',str(data),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                for p in reversed(patches):p.stop()
                os.environ['PATH']=previous

if __name__=='__main__':unittest.main()
