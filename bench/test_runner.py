"""Offline checks for the benchmark runner and the generated publication."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault('XTOOLS_BENCH_HOME', str(Path(__file__).parent / '.test-cache'))
import report
import run


class RunnerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.info = dict(date='test', machine='test', os='test', cores=1, runs=2, complete=False)
        self.run = run.Run(self.folder, self.info, 2)

    def test_output_mismatch_and_failure_are_excluded(self):
        def command(text):
            return [sys.executable, '-c', text], None
        commands = {'xawk': command('print(1)'), 'bawk': command('print(2)'),
                    'awk': command('print(1)'), 'mawk': command('raise SystemExit(2)')}
        with patch.object(run, 'timed', return_value=dict(times=[1, 2], median=1.5)) as timer, \
                patch.object(run.suite, 'tool_version', return_value='test'):
            self.run.record('xawk', 'Output check', self.folder, commands, 'awk', 'exact')
        self.assertEqual(timer.call_count, 2)
        for name in ('bawk', 'mawk'):
            cell = self.info['rows'][0]['cells'][name]
            self.assertIn('error', cell)
            self.assertNotIn('median', cell)

    def test_missing_reference_never_gives_a_win(self):
        commands = {'xawk': ([sys.executable, '-c', 'print(1)'], None)}
        with patch.object(run, 'timed') as timer, patch.object(run.suite, 'tool_version', return_value='test'):
            self.run.record('xawk', 'Absent reference', self.folder, commands, 'awk', 'exact')
        timer.assert_not_called()
        report.generate(self.folder)
        self.assertNotIn('[—]', (self.folder / 'assets/xawk-dark.svg').read_text())

    def test_report_is_reproducible_and_rejects_edited_medians(self):
        self.info['rows'] = [dict(group='xawk', scenario='Filter <text>', cells={
            'xawk': dict(times=[.005, .005], median=.005),
            'bawk': dict(times=[.004, .004], median=.004)})]
        self.run.save()
        report.generate(self.folder)
        paths = list((self.folder / 'assets').glob('*.svg'))
        self.assertEqual(len(paths), 4)
        first = [p.read_bytes() for p in paths]
        report.generate(self.folder)
        self.assertEqual(first, [p.read_bytes() for p in paths])
        for path in paths:
            self.assertIn('[4.00]', list(ElementTree.parse(path).getroot().itertext()))
        with self.assertRaises(SystemExit):
            report.update_readme(self.folder, self.folder)
        self.info['rows'][0]['cells']['xawk']['median'] = .001
        self.run.save()
        with self.assertRaises(ValueError):
            report.generate(self.folder)

    def test_csv_fields_matter_even_when_row_counts_match(self):
        self.assertNotEqual(run.signature('csv_rows_count', b'a,b\n', 'xcsv'),
                            run.signature('csv_rows_count', b'b,a\n', 'qsv'))

    def test_selected_inputs(self):
        names, tools = run.requirements({'xawk'})
        self.assertEqual(names, {'awk'})
        self.assertIn('bawk', tools)
        self.assertNotIn('docker', tools)
        self.assertIn('pcre.txt', run.requirements({'xgrep'})[0])

    def test_retired_trees_stay_out_of_new_and_saved_reports(self):
        retired = {'export', 'linux-nogit', 'chromium-500k'}
        names, _ = run.requirements(set(run.TOOLS + ['blood', 'rawgrep']))
        self.assertFalse(retired & names)
        self.info['rows'] = [
            dict(group='xgrep', input=name, scenario=name, cells={})
            for name in [*retired, 'linux', 'subtitles']
        ]
        self.run.save()
        rows = report.read_run(self.folder)['rows']
        self.assertEqual([r['input'] for r in rows], ['linux', 'subtitles'])


if __name__ == '__main__':
    unittest.main()
