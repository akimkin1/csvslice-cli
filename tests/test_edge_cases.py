import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from csvslice import main


class EdgeCaseCliTest(unittest.TestCase):
    def test_rejects_unknown_output_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'data.csv'
            source.write_text('id,status\n1,active\n', encoding='utf-8')
            errors = io.StringIO()
            with redirect_stderr(errors):
                code = main([str(source), '--columns', 'id,email'])
            self.assertEqual(code, 2)
            self.assertIn('unknown column', errors.getvalue())

    def test_rejects_empty_column_list(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'data.csv'
            source.write_text('id,status\n1,active\n', encoding='utf-8')
            errors = io.StringIO()
            with redirect_stderr(errors):
                code = main([str(source), '--columns', ' , '])
            self.assertEqual(code, 2)
            self.assertIn('columns must name', errors.getvalue())

    def test_rejects_multi_character_delimiter(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'data.csv'
            source.write_text('id,status\n1,active\n', encoding='utf-8')
            errors = io.StringIO()
            with redirect_stderr(errors):
                code = main([str(source), '--delimiter', '::'])
            self.assertEqual(code, 2)
            self.assertIn('one character', errors.getvalue())


if __name__ == '__main__':
    unittest.main()
