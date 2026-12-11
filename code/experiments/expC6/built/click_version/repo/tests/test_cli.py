from click.testing import CliRunner

from csvtidy.cli import main, tidy_rows, write_rows


def test_tidy_rows():
    rows = [[" a ", "b"], ["", " "], ["a", "b "], ["c", "d"]]
    assert tidy_rows(rows) == [["a", "b"], ["a", "b"], ["c", "d"]]
    assert tidy_rows(rows, drop_empty=False, dedupe=True) == [["a", "b"], ["", ""], ["c", "d"]]


def test_write_rows():
    assert write_rows([["a", "b,c"], ["1", "2"]]) == 'a,"b,c"\n1,2\n'


def test_cli_tidies_file(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text(" x , y \n,\n x , y \n1,2\n")
    result = CliRunner().invoke(main, [str(src), "--dedupe"])
    assert result.exit_code == 0
    assert result.output == "x,y\n1,2\n"


def test_cli_rejects_long_delimiter(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("a,b\n")
    result = CliRunner().invoke(main, [str(src), "-d", ";;"])
    assert result.exit_code == 2


def test_version_without_source():
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0, result.output
    assert "1.4.2" in result.output
