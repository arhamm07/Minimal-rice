"""Exercise the greeter upgrade using a disposable theme and no administrator rights."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('login_colors', ROOT/'integration/login-colors.py')
login = importlib.util.module_from_spec(spec)
spec.loader.exec_module(login)


class RidgelineTest(unittest.TestCase):
    def test_greeter_artwork_is_backed_up_and_installed(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            theme = base/'theme'
            theme.mkdir()
            (theme/'Main.qml').write_bytes(b'previous theme')
            art = theme/'ridgeline.png'
            art.write_bytes(b'previous image')
            with (patch.object(login, 'THEME', theme), patch.object(login, 'BACKUPS', base/'backups'),
                  patch.object(login.subprocess, 'run'), patch.object(login, 'owned_theme', return_value=True)):
                login.install(1000, 'd3b69c')
            backup, = (base/'backups').iterdir()
            self.assertEqual((backup/art.name).read_bytes(), b'previous image')
            self.assertEqual(art.read_bytes(), login.SOURCE.with_name(art.name).read_bytes())
            self.assertEqual((theme/'Main.qml').read_bytes(), login.SOURCE.read_bytes())
            self.assertEqual((theme/'theme.conf.user').read_text(), '[General]\nMinimalAccent=d3b69c\n')
