import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from csvslice import (
    main,
    matches,
    parse_assignment,
    parse_columns,
    parse_where,
    slice_rows,
)


class ParseAssignmentTest(unittest.TestCase):
    def test_splits_first_equals_sign(self):
        self.assertEqual(parse_assignment('note=a=b'), ('note', 'a=b'))

    def test_rejects_missing_separator(self):
        with self.assertRaises(ValueError):
            parse_assignment('status')

    def test_rejects_empty_column(self):
        with self.assertRaises(ValueError):
            parse_assignment('=active')


class ParseWhereTest(unittest.TestCase):
    def test_collects_repeated_predicates(self):
        self.assertEqual(
            parse_where(['status=active', 'role=admin']),
            {'status': 'active', 'role': 'admin'},
        )

    def test_last_value_wins_for_duplicate_column(self):
        self.assertEqual(
            parse_where(['status=active', 'status=paused']),
            {'status': 'paused'},
        )


class ParseColumnsTest(unittest.TestCase):
    def test_defaults_to_all_columns(self):
        self.assertEqual(parse_columns(None, ['id', 'name']), ['id', 'name'])

    def test_preserves_requested_order(self):
        self.assertEqual(parse_columns('name,id', ['id', 'name']), ['name', 'id'])

    def test_removes_duplicate_columns(self):
        self.assertEqual(parse_columns('id,id,name', ['id', 'name']), ['id', 'name'])

    def test_rejects_unknown_column(self):
        with self.assertRaises(ValueError):
            parse_columns('id,email', ['id', 'name'])

    def test_rejects_blank_column_list(self):
        with self.assertRaises(ValueError):
            parse_columns(' , ', ['id', 'name'])


class RowLogicTest(unittest.TestCase):
    def test_matches_requires_every_predicate(self):
        row = {'status': 'active', 'role': 'admin'}
        self.assertTrue(matches(row, {'status': 'active'}))
        self.assertFalse(matches(row, {'status': 'active', 'role': 'user'}))

    def test_slice_rows_projects_and_filters(self):
        rows = [
            {'id': '1', 'name': 'Ada', 'status': 'active'},
            {'id': '2', 'name': 'Bob', 'status': 'paused'},
        ]
        result = list(slice_rows(rows, {'status': 'active'}, ['id', 'name']))
        self.assertEqual(result, [{'id': '1', 'name': 'Ada'}])


class CliTest(unittest.TestCase):
    def test_writes_filtered_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'data.csv'
            target = root / 'out.csv'
            source.write_text(
                'id,name,status\n1,Ada,active\n2,Bob,paused\n3,Cyd,active\n',
                encoding='utf-8',
            )
            code = main(
                [
                    str(source),
                    '--where',
                    'status=active',
                    '--columns',
                    'id,name',
                    '--output',
                    str(target),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(
                target.read_text(encoding='utf-8').splitlines(),
                ['id,name', '1,Ada', '3,Cyd'],
            )

    def test_prints_to_stdout_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'data.csv'
            source.write_text('id,status\n1,active\n2,paused\n', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(source), '--where', 'status=active'])
            self.assertEqual(code, 0)
            self.assertEqual(output.getvalue().splitlines(), ['id,status', '1,active'])

    def test_reports_unknown_where_column(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'data.csv'
            source.write_text('id,status\n1,active\n', encoding='utf-8')
            errors = io.StringIO()
            with redirect_stderr(errors):
                code = main([str(source), '--where', 'state=active'])
            self.assertEqual(code, 2)
            self.assertIn('unknown where column', errors.getvalue())

    def test_reports_missing_input_file(self):
        errors = io.StringIO()
        with redirect_stderr(errors):
            code = main(['/path/that/does/not/exist.csv'])
        self.assertEqual(code, 2)
        self.assertIn('csvslice:', errors.getvalue())

    def test_supports_custom_delimiter(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'data.csv'
            source.write_text('id;status\n1;active\n2;paused\n', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(
                    [str(source), '--where', 'status=active', '--delimiter', ';']
                )
            self.assertEqual(code, 0)
            self.assertEqual(output.getvalue().splitlines(), ['id;status', '1;active'])


if __name__ == '__main__':
    unittest.main()
