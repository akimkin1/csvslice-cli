# csvslice-cli

A small command-line tool that filters CSV rows with equality checks and keeps only the columns you ask for. It uses only the Python standard library and expects a UTF-8 file with a header row.

Run it from the repository root:

```sh
python csvslice.py data.csv --where status=active --columns id,name
```

Add `--output result.csv` to write to a file instead of standard output. Repeat `--where` to require more than one match, and pass `--delimiter ';'` for semicolon-separated input. Column names are matched exactly and values are compared as text.
