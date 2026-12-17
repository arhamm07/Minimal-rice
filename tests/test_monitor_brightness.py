from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import monitor_brightness as monitor


class MonitorTests(unittest.TestCase):
    def test_connector_lookup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            port = root / 'card1-HDMI-A-1'
            port.mkdir()
            (port / 'status').write_text('connected\n')
            (port / 'ddc').symlink_to('i2c-3')
            self.assertEqual(monitor.bus_for('HDMI-A-1', root), '3')
            (port / 'status').write_text('disconnected')
            for name in ('HDMI-A-1', 'eDP-1', '../i2c-0'):
                with self.assertRaises(ValueError):
                    monitor.bus_for(name, root)

    @patch.object(monitor, 'bus_for', return_value='3')
    @patch.object(monitor, 'ddc')
    def test_range_and_write(self, ddc, _):
        ddc.return_value = 'VCP 10 C    80   200\n'
        self.assertEqual(monitor.brightness('HDMI-A-1'), {'percent': 40, 'maximum': 200})
        ddc.assert_called_once_with('3', 'getvcp', '10')
        monitor.brightness('HDMI-A-1', 75, 200)
        ddc.assert_called_with('3', 'setvcp', '10', '150')

    @patch.object(monitor, 'bus_for', return_value='3')
    @patch.object(monitor, 'ddc')
    def test_invalid_input(self, ddc, _):
        for value in [-1, 101]:
            with self.assertRaises(ValueError):
                monitor.brightness('HDMI-A-1', value, 100)
        ddc.assert_not_called()
        for response in ('VCP 10 C 0 0', 'VCP 10 C 101 100', 'VCP 10 ERR'):
            ddc.return_value = response
            with self.assertRaises(ValueError):
                monitor.brightness('HDMI-A-1')
