import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import bootstrap

class BootstrapTest(unittest.TestCase):
    def test_installs_first_time_and_when_requirements_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); env=root/'.venv'; python=env/'bin'/'python'; stamp=env/'.requirements.sha256'
            (root/'requirements.txt').write_text('example==1\n')
            class Builder:
                def __init__(self,**kwargs):pass
                def create(self,path):python.parent.mkdir(parents=True);python.touch()
            with patch.object(bootstrap,'ROOT',root),patch.object(bootstrap,'ENV',env),patch.object(bootstrap,'PYTHON',python),patch.object(bootstrap,'STAMP',stamp),patch.object(bootstrap.venv,'EnvBuilder',Builder),patch.object(bootstrap.subprocess,'run') as install,patch.object(bootstrap.subprocess,'call',return_value=0):
                bootstrap.main();self.assertEqual(install.call_count,1)
                bootstrap.main();self.assertEqual(install.call_count,1)
                (root/'requirements.txt').write_text('example==2\n')
                bootstrap.main();self.assertEqual(install.call_count,2)

if __name__=='__main__':unittest.main()
