'''Filter CSV rows with equality predicates and selected columns.'''

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Iterable, Sequence, TextIO


def parse_assignment(raw: str) -> tuple[str, str]:
    '''Split a COLUMN=VALUE predicate and validate the column name.'''
    key, separator, value = raw.partition('=')
    key = key.strip()
    if not separator or not key:
        raise ValueError(f'invalid predicate: {raw!r}')
    return key, value.strip()


def parse_where(items: Sequence[str]) -> dict[str, str]:
    '''Turn repeated --where values into a predicate mapping.'''
    predicates: dict[str, str] = {}
    for item in items:
        key, value = parse_assignment(item)
        predicates[key] = value
    return predicates


def parse_columns(raw: str | None, fieldnames: Sequence[str]) -> list[str]:
    '''Resolve the requested column list, preserving input order.'''
    if raw is None:
        return list(fieldnames)
    columns = [part.strip() for part in raw.split(',') if part.strip()]
    if not columns:
        raise ValueError('columns must name at least one column')
    unknown = [name for name in columns if name not in fieldnames]
    if unknown:
        raise ValueError(f'unknown column(s): {", ".join(unknown)}')
    return list(dict.fromkeys(columns))


def matches(row: dict[str, str], predicates: dict[str, str]) -> bool:
    '''Return True when every predicate equals the row value.'''
    return all(row.get(column) == value for column, value in predicates.items())


def slice_rows(
    rows: Iterable[dict[str, str]],
    predicates: dict[str, str],
    columns: Sequence[str],
) -> Iterable[dict[str, str]]:
    '''Yield projected rows that satisfy all predicates.'''
    for row in rows:
        if matches(row, predicates):
            yield {column: row.get(column, '') for column in columns}


def write_csv(
    handle: TextIO,
    columns: Sequence[str],
    rows: Iterable[dict[str, str]],
    delimiter: str,
) -> None:
    '''Write projected rows with a header using the requested delimiter.'''
    writer = csv.DictWriter(
        handle,
        fieldnames=list(columns),
        delimiter=delimiter,
        extrasaction='ignore',
    )
    writer.writeheader()
    for row in rows:
        writer.writerow(row)


def run(
    input_path: Path,
    output_path: Path | None,
    where_items: Sequence[str],
    columns_raw: str | None,
    delimiter: str,
) -> int:
    '''Read, filter, project, and write one CSV stream.'''
    if len(delimiter) != 1:
        raise ValueError('delimiter must be one character')

    with input_path.open(newline='', encoding='utf-8') as source:
        reader = csv.DictReader(source, delimiter=delimiter)
        fieldnames = reader.fieldnames
        if not fieldnames:
            raise ValueError('input CSV has no header row')

        predicates = parse_where(where_items)
        unknown = sorted(set(predicates) - set(fieldnames))
        if unknown:
            raise ValueError(f'unknown where column(s): {", ".join(unknown)}')

        columns = parse_columns(columns_raw, fieldnames)
        rows = slice_rows(reader, predicates, columns)

        if output_path is None:
            write_csv(sys.stdout, columns, rows, delimiter)
            return 0

        with output_path.open('w', newline='', encoding='utf-8') as target:
            write_csv(target, columns, rows, delimiter)
        return 0


def build_parser() -> argparse.ArgumentParser:
    '''Build the command-line parser.'''
    parser = argparse.ArgumentParser(
        prog='csvslice',
        description='Filter CSV rows by equality predicates and select columns.',
    )
    parser.add_argument('input', type=Path, help='input CSV file')
    parser.add_argument(
        '--where',
        action='append',
        default=[],
        metavar='COLUMN=VALUE',
        help='equality predicate; repeat for multiple conditions',
    )
    parser.add_argument(
        '--columns',
        help='comma-separated columns to keep; defaults to every column',
    )
    parser.add_argument(
        '--output',
        type=Path,
        help='write the result to this file instead of stdout',
    )
    parser.add_argument(
        '--delimiter',
        default=',',
        help='single-character field delimiter (default: ,)',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    '''Run the CLI and return a process exit code.'''
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(
            input_path=args.input,
            output_path=args.output,
            where_items=args.where,
            columns_raw=args.columns,
            delimiter=args.delimiter,
        )
    except (OSError, ValueError, csv.Error) as exc:
        print(f'csvslice: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
