"""Behavior checks for the handwriting adapter and STA integration."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from handwriting_sta import prepare, run_sta, load_recordings, draw_svg


def recording(points):
    return {"source": "test.txt", "coordinates": [
        {"Ti": t, "X": x, "Y": y} for t, x, y in points]}


class HandwritingTests(unittest.TestCase):
    def test_time_differences_and_max_boundary(self):
        data = [recording([(0, 0, 0), (7, 5, 5), (15, 10, 10)])]
        seq, grid, info = prepare(data, 2, 2, [0, 0, 10, 10])
        self.assertEqual(seq['recording_1'], [['R1C1', 7], ['R2C2', 8], ['R2C2', 0]])
        self.assertEqual(info[0]['elapsed_ms'], 15)

    def test_grid_is_shared_not_per_recording(self):
        data = [recording([(0, 0, 0), (10, 1, 1)]), recording([(0, 9, 9), (10, 10, 10)])]
        seq, _, _ = prepare(data, 2, 2)
        self.assertEqual(seq['recording_1'][1][0], 'R1C1')
        self.assertEqual(seq['recording_2'][0][0], 'R2C2')

    def test_timestamps_must_not_go_backwards(self):
        with self.assertRaisesRegex(ValueError, 'backwards'):
            prepare([recording([(7, 0, 0), (0, 1, 1)])])

    def test_duplicate_times_retained(self):
        seq, _, _ = prepare([recording([(0, 0, 0), (0, 0, 0), (7, 1, 1)])])
        self.assertEqual([p[1] for p in seq['recording_1']], [0, 7, 0])

    def test_missing_times_rejected(self):
        with self.assertRaisesRegex(ValueError, 're-extract'):
            prepare([{'coordinates': [[1, 2], [2, 3]]}])

    def test_invalid_bounds_and_outside_points(self):
        for bounds in ([0, 0, 0, 0], [0, 0, 1, float('nan')], [0, 0, 1, 1]):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                prepare([recording([(0, 0, 0), (7, 2, 2)])], bounds=bounds)

    def test_known_common_path_and_duration(self):
        seq = {'one': [['A', 10], ['B', 20], ['C', 0]],
               'two': [['A', 15], ['B', 25], ['C', 0]]}
        original = copy.deepcopy(seq)
        result = run_sta(seq, ['A', 'B', 'C'])
        self.assertEqual(result['path'], ['A', 'B', 'C'])
        self.assertEqual([r['duration_ms'] for r in result['ranked_instances']], [25, 45, 0])
        self.assertEqual(seq, original)

    def test_no_common_area(self):
        result = run_sta({'one': [['A', 10]], 'two': [['B', 10]]}, ['A', 'B'])
        self.assertEqual(result['status'], 'no_shared_instances')
        self.assertEqual(result['path'], [])

    def test_full_labels_survive(self):
        result = run_sta({'one': [['R1C1', 10], ['R1C2', 10], ['R1C1', 0]]}, ['R1C1', 'R1C2'])
        self.assertEqual(result['path'], ['R1C1', 'R1C2', 'R1C1'])

    def test_nested_zip_and_json_equivalence(self):
        data = '#Ti X Y\n#Data:\n0 0 0\n7 10 10\n'
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / 'input.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('root/writer/a.txt', data)
                z.writestr('root/writer/info.txt', 'Subject info')
            zip_records = load_recordings([archive], 'utf-8-sig')
            saved = Path(folder) / 'input.json'
            saved.write_text(json.dumps({'recordings': zip_records}))
            json_records = load_recordings([saved], 'utf-8-sig')
            self.assertEqual(prepare(zip_records)[0], prepare(json_records)[0])
            self.assertEqual(len(zip_records), 1)
            seq, grid, _ = prepare(zip_records)
            result = run_sta(seq, [a['label'] for a in grid['areas']])
            result['grid'] = grid
            root = ET.fromstring(draw_svg(result, zip_records))
            self.assertTrue(root.tag.endswith('svg'))


if __name__ == '__main__':
    unittest.main()
