"""Build invariants for the 3D player and the optional mark-free export."""
from binascii import crc32
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import DATA, build, indices
from levels import extract


class PlayerTests(unittest.TestCase):
    def test_monthly_levels_require_complete_lake_ontario_years(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'test.csv'
            lines = ['# source metadata,,,', 'time,start,end,level']
            for year in range(1991,2026):
                for month in range(1,13):
                    value = 74+month/100+int(year > 2020)
                    lines.append(f'{month}/1/{year},,,{value}')
            path.write_text('\n'.join(lines))
            data = extract(path)
            self.assertEqual(data['normal'][0],74.01)
            self.assertEqual(data['2025'][-1],75.12)
            self.assertNotIn('2005',data)
            self.assertEqual(len(data['2006']),12)
            for bad in [lines[:-1],lines[:16]+lines[17:],lines+lines[-1:]]:
                path.write_text('\n'.join(bad))
                with self.assertRaises(ValueError):
                    extract(path)

    def test_palette_conversion_keeps_every_compressed_row(self):
        for file in ('orbit-ground.png', 'orbit-dark.png', 'orbit-night.png'):
            png = (DATA/file).read_bytes()
            gray, palette = indices(png)
            source_len = int.from_bytes(png[33:37], 'big')
            self.assertEqual(len(palette), 768)
            self.assertEqual(palette[:source_len], png[41:41+source_len])
            self.assertEqual(gray[:25], png[:25])
            self.assertEqual(gray[25], 0)
            self.assertEqual(gray[29:33], crc32(gray[12:29]).to_bytes(4, 'big'))
            self.assertEqual(gray[33:], png[45+source_len:])
            self.assertEqual(gray[37:41], b'IDAT')

    def test_rejects_a_full_colour_atlas(self):
        with self.assertRaises(ValueError):
            indices(b'not indexed')

    def test_web_build_contains_data_but_can_exclude_team_art(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            build(directory, web=True, crests=False)
            html = (directory/'index.html').read_text()
            for text in ('const Crests', '/*CRESTS*/', '/*LEVELS*/', '/*DATA*/', 'METROLINX_API_KEY'):
                self.assertFalse(text in html, text)
            for text in ('function jersey(', 'function orbitRenderer', 'permission of Metrolinx'):
                self.assertTrue(text in html, text)
            self.assertFalse('<meta name="rail-updates"' in html)
            self.assertEqual(len(list(directory.glob('*.bin'))), 13)
            self.assertEqual(len(list(directory.glob('*.png'))), 11)
            for asset in directory.iterdir():
                if asset.suffix!='.html':
                    self.assertTrue(asset.name in html, asset.name)
