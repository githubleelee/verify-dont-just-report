"""Command-line interface.

    csvtidy [OPTIONS] SOURCE

Reads the CSV file SOURCE, trims whitespace in every cell, optionally drops
empty rows and duplicate rows, and writes the result to standard output (or
to ``--output``).
"""
import csv
import io

import click

from csvtidy import __version__

PROG_NAME = "csvtidy"


def tidy_rows(rows, drop_empty=True, dedupe=False):
    """Trimmed rows; empty rows and repeated rows are removed when asked."""
    seen = set()
    out = []
    for row in rows:
        cells = [cell.strip() for cell in row]
        if drop_empty and not any(cells):
            continue
        key = tuple(cells)
        if dedupe and key in seen:
            continue
        seen.add(key)
        out.append(cells)
    return out


def write_rows(rows, delimiter=","):
    """Rows as CSV text."""
    buf = io.StringIO()
    csv.writer(buf, delimiter=delimiter, lineterminator="\n").writerows(rows)
    return buf.getvalue()


@click.command(name=PROG_NAME)
@click.argument("source", type=click.File("r", encoding="utf-8"))
@click.option("-o", "--output", type=click.File("w", encoding="utf-8"), default="-", help="Where to write the result.")
@click.option("-d", "--delimiter", default=",", show_default=True, help="Field delimiter of SOURCE and output.")
@click.option("--keep-empty", is_flag=True, help="Keep rows whose cells are all empty.")
@click.option("--dedupe", is_flag=True, help="Drop rows that repeat an earlier row.")
@click.option("--version", "show_version", is_flag=True, help="Show the version and exit.")
def main(source, output, delimiter, keep_empty, dedupe, show_version):
    """Tidy the CSV file SOURCE."""
    if show_version:
        click.echo(f"{PROG_NAME} {__version__}")
        return
    if len(delimiter) != 1:
        raise click.BadParameter("must be a single character", param_hint="--delimiter")
    rows = tidy_rows(csv.reader(source, delimiter=delimiter), drop_empty=not keep_empty, dedupe=dedupe)
    output.write(write_rows(rows, delimiter=delimiter))


if __name__ == "__main__":
    main()
