import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from diskrep.cli import build_parser, main


class CliTests(unittest.TestCase):
    def test_defaults(self):
        args = build_parser().parse_args([])
        self.assertEqual(args.path, '.')
        self.assertEqual(args.top, 15)
        self.assertFalse(args.as_json)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cache').mkdir()
            (root / 'cache' / 'blob').write_bytes(b'a' * 2048)
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), '--json', '--top', '1'])
            self.assertEqual(code, 0)
            self.assertIn('cache', buffer.getvalue())

    def test_missing_path_exits_two(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = main(['/definitely/not/here'])
        self.assertEqual(code, 2)
        self.assertIn('path not found', stderr.getvalue())

    def test_top_guard(self):
        with self.assertRaises(SystemExit) as caught:
            main(['.', '--top', '0'])
        self.assertEqual(caught.exception.code, 2)

    def test_min_mb_guard(self):
        with self.assertRaises(SystemExit) as caught:
            main(['.', '--min-mb', '-1'])
        self.assertEqual(caught.exception.code, 2)
