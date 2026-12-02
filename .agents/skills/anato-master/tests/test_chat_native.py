import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import chat_native as c


class ChatNative(unittest.TestCase):
    def test_real_smoke(self):
        with tempfile.TemporaryDirectory() as d:
            r = c.probe(d)
            self.assertTrue(r['ready'], r['errors'])
            self.assertEqual(r['smoke']['frames'], 24)
            self.assertTrue(r['smoke']['decoded'])
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_missing_encoder_blocks(self):
        with patch.object(c.shutil, 'which', return_value=None):
            r = c.probe('.')
            self.assertFalse(r['ready'])
            self.assertIsNone(r['smoke'])

    def test_block_does_not_invoke_orchestrator(self):
        with patch.object(c, 'probe', return_value={'ready': False}), \
             patch.object(c.subprocess, 'call') as call, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(c.main(['--run-project', 'private']), 2)
            call.assert_not_called()

    def test_passes_arguments_without_shell(self):
        with patch.object(c, 'probe', return_value={'ready': True}), \
             patch.object(c.Path, 'is_file', return_value=True), \
             patch.object(c.subprocess, 'call', return_value=7) as call, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(c.main(['--run-project', 'private project', '--', '--status']), 7)
            self.assertEqual(call.call_args.args[0][-2:], ['private project', '--status'])


if __name__ == '__main__':
    unittest.main()
