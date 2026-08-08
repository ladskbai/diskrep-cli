import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from diskrep.core import format_bytes, format_table, scan, to_json


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'alpha').mkdir()
        (self.root / 'alpha' / 'a.bin').write_bytes(b'x' * 2048)
        (self.root / 'beta').mkdir()
        (self.root / 'beta' / 'b.bin').write_bytes(b'y' * 1024)
        (self.root / 'loose.txt').write_bytes(b'z' * 512)

    def tearDown(self):
        self.tmp.cleanup()

    def test_groups_top_level_entries(self):
        result = scan(self.root)
        self.assertEqual([entry.name for entry in result.entries], ['alpha', 'beta', 'loose.txt'])
        self.assertEqual(result.total_bytes, 3584)
        self.assertEqual(result.entries[0].size, 2048)

    def test_min_bytes_and_top(self):
        result = scan(self.root, min_bytes=1000, top=1)
        self.assertEqual(len(result.entries), 1)
        self.assertEqual(result.entries[0].name, 'alpha')

    def test_no_files(self):
        result = scan(self.root, include_files=False)
        self.assertEqual([entry.name for entry in result.entries], ['alpha', 'beta'])

    def test_exclude(self):
        result = scan(self.root, exclude=['beta'])
        self.assertEqual(result.skipped_entries, 1)
        self.assertNotIn('beta', [entry.name for entry in result.entries])

    def test_symlink_is_skipped(self):
        link = self.root / 'link'
        try:
            link.symlink_to(self.root / 'alpha', target_is_directory=True)
        except OSError:
            self.skipTest('symlinks unavailable')
        result = scan(self.root)
        self.assertEqual(next(entry.size for entry in result.entries if entry.name == 'link'), 0)


class FormatTests(unittest.TestCase):
    def test_format_bytes(self):
        self.assertEqual(format_bytes(512), '512 B')
        self.assertEqual(format_bytes(2048), '2.0 KB')

    def test_json_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / 'data').mkdir()
            (path / 'data' / 'file').write_bytes(b'a' * 32)
            result = scan(path)
            payload = to_json(result)
            self.assertIn('root', payload)
            self.assertIn('entries', payload)

    def test_table_contains_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = scan(tmp)
            self.assertIn('TOTAL', format_table(result))
