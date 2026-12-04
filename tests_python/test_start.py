import errno
import os
import unittest
from unittest.mock import patch
import run

class StartTest(unittest.TestCase):
    def test_existing_instance_opens_browser(self):
        with patch.dict(os.environ, {'FORM_APP_PORT':'8765'}), patch.object(run,'create_server',side_effect=OSError(errno.EADDRINUSE,'busy')), patch.object(run,'same_instance',return_value=True), patch.object(run.webbrowser,'open') as browser:
            self.assertEqual(run.main(),0)
            browser.assert_called_once_with('http://127.0.0.1:8765/')
    def test_foreign_instance_is_not_opened(self):
        with patch.dict(os.environ, {'FORM_APP_PORT':'8765'}), patch.object(run,'create_server',side_effect=OSError(errno.EADDRINUSE,'busy')), patch.object(run,'same_instance',return_value=False), patch.object(run.webbrowser,'open') as browser:
            self.assertEqual(run.main(),1)
            browser.assert_not_called()
    def test_bad_port_has_clear_error(self):
        with patch.dict(os.environ, {'FORM_APP_PORT':'oops'}):
            with self.assertRaisesRegex(SystemExit,'FORM_APP_PORT'): run.main()

if __name__ == '__main__': unittest.main()
