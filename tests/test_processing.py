from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

from main import (
    clean_dataframe,
    filter_by_price,
    process_file,
    read_file,
    remove_duplicates,
    save_file,
    validate_min_price,
)


@pytest.fixture
def products():
    return pd.DataFrame({
        "Товар": ["Мышь", "Монитор", "Монитор", None, "Клавиатура"],
        "Цена": [1500, 15000, 15000, 9000, 3200],
    })


@pytest.mark.parametrize("extension", [".csv", ".xlsx"])
def test_read_and_save(products, tmp_path, extension):
    path = tmp_path / "nested" / ("products" + extension)
    save_file(products, path)
    result = read_file(path)
    pd.testing.assert_frame_equal(result, products)


def test_clean_and_duplicates(products):
    original = products.copy(deep=True)
    cleaned = clean_dataframe(products)
    unique = remove_duplicates(cleaned)
    assert len(cleaned) == 4
    assert len(unique) == 3
    assert list(unique.index) == [0, 1, 4]
    pd.testing.assert_frame_equal(products, original)


@pytest.mark.parametrize("threshold, expected", [(None, 3), (3000, 2), (15000, 0)])
@pytest.mark.parametrize("extension", [".csv", ".xlsx"])
def test_process(products, tmp_path, threshold, expected, extension):
    source = tmp_path / "input.csv"
    output = tmp_path / ("result" + extension)
    save_file(products, source)
    original_bytes = source.read_bytes()
    result = process_file(source, output, threshold)
    assert len(result) == expected
    pd.testing.assert_frame_equal(
        read_file(output), result.reset_index(drop=True), check_dtype=not result.empty
    )
    assert source.read_bytes() == original_bytes


@pytest.mark.parametrize("price", [None, "", " ", "ошибка", float("inf")])
def test_invalid_prices(tmp_path, price):
    source = tmp_path / "input.csv"
    save_file(pd.DataFrame({"Цена": [price], "Товар": ["A"]}), source)
    with pytest.raises(ValueError):
        process_file(source, tmp_path / "out.csv", 10)
    assert not (tmp_path / "out.csv").exists()


@pytest.mark.parametrize("price", [-1, "abc", float("nan"), float("inf"), True])
def test_invalid_threshold(price):
    with pytest.raises(ValueError):
        validate_min_price(price)


def test_price_column_required():
    with pytest.raises(ValueError, match="Цена"):
        filter_by_price(pd.DataFrame({"Товар": ["A"]}), 10)


def test_invalid_paths(products, tmp_path):
    with pytest.raises(FileNotFoundError):
        read_file(tmp_path / "missing.csv")
    with pytest.raises(ValueError):
        read_file(tmp_path)
    unsupported = tmp_path / "input.txt"
    unsupported.write_text("test", encoding="utf-8")
    with pytest.raises(ValueError):
        read_file(unsupported)
    with pytest.raises(ValueError):
        save_file(products, tmp_path / "out.txt")


def test_source_protected(products, tmp_path):
    source = tmp_path / "input.csv"
    save_file(products, source)
    original = source.read_bytes()
    with pytest.raises(ValueError, match="исходным"):
        process_file(source, source)
    assert source.read_bytes() == original


def test_read_errors(tmp_path):
    csv = tmp_path / "broken.csv"
    csv.write_text("a,b\n1,2\n3,4,5\n", encoding="utf-8")
    xlsx = tmp_path / "broken.xlsx"
    xlsx.write_bytes(b"not an Excel file")
    for path in (csv, xlsx):
        with pytest.raises(ValueError, match="прочитать"):
            read_file(path)


def test_permission_errors(products, tmp_path):
    source = tmp_path / "input.csv"
    save_file(products, source)
    with patch("main.read_csv_file", side_effect=PermissionError("denied")):
        with pytest.raises(ValueError, match="прочитать"):
            read_file(source)
    with patch.object(pd.DataFrame, "to_csv", side_effect=PermissionError("denied")):
        with pytest.raises(ValueError, match="сохранить"):
            save_file(products, tmp_path / "out.csv")

@pytest.mark.parametrize("extension", [".csv", ".xlsx"])
@pytest.mark.parametrize("threshold", [None, 3000])
def test_empty_table(tmp_path, extension, threshold):
    source = tmp_path / ("input" + extension)
    output = tmp_path / ("output" + extension)
    save_file(pd.DataFrame(columns=["Товар", "Цена"]), source)
    messages = []
    result = process_file(source, output, threshold, report=messages.append)
    assert result.empty
    assert list(read_file(output).columns) == ["Товар", "Цена"]
    assert messages


def test_empty_csv_is_reported(tmp_path):
    source = tmp_path / "empty.csv"
    source.write_bytes(b"")
    with pytest.raises(ValueError, match="прочитать"):
        read_file(source)


def test_reporting_is_local(products, tmp_path, capsys):
    source = tmp_path / "input.csv"
    save_file(products, source)
    messages = []
    process_file(source, tmp_path / "output.csv", 3000, report=messages.append)
    assert messages
    assert capsys.readouterr().out == ""
