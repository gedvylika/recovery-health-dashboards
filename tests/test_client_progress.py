import getpass
import io
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from recovery_health_dashboard import client

class ClientProgressTests(unittest.TestCase):
    def test_windows_non_console_fails_before_reading_key(self):
        with patch.object(client.os,"name","nt"), patch.object(client.sys.stdin,"isatty",return_value=False), patch.object(client.getpass,"getpass") as ask:
            with self.assertRaisesRegex(client.SyncError,"PowerShell"):
                client.prompt_key()
            ask.assert_not_called()

    def test_refuse_getpass_echo_fallback(self):
        with patch.object(client.getpass,"getpass",side_effect=getpass.GetPassWarning):
            with self.assertRaisesRegex(client.SyncError,"Secure key input"):
                client.prompt_key()

    def test_retry_progress_does_not_log_secrets(self):
        c=client.GarminClient.__new__(client.GarminClient)
        c.opener=Mock()
        response=Mock()
        response.__enter__=Mock(return_value=response)
        response.__exit__=Mock(return_value=False)
        response.read.return_value=b"SECRET_RESPONSE"
        c.opener.open.side_effect=[urllib.error.URLError("SECRET_URL"),response]
        buf=io.StringIO()
        with patch.object(client.time,"sleep"), redirect_stdout(buf):
            self.assertEqual(c.request(client.TOKEN_PATH,"SECRET_AUTH",params={"raw":"SECRET_URL"}),b"SECRET_RESPONSE")
        log=buf.getvalue()
        self.assertIn("request 1/4",log)
        self.assertIn("retrying",log)
        self.assertIn("request 2/4",log)
        self.assertIn("received response",log)
        self.assertNotIn("SECRET",log)

if __name__=="__main__":
    unittest.main()
