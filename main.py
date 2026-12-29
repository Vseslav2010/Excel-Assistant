import argparse
import math
import sys
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd


def read_csv_file(path):
    return pd.read_csv(path)


def read_excel_file(path):
    return pd.read_excel(path)


def read_file(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {path}")
    if not path.is_file():
        raise ValueError(f"Указанный путь не является файлом: {path}")

    extension = path.suffix.lower()
    if extension not in (".csv", ".xlsx"):
        raise ValueError(f"Неподдерживаемый формат файла: {extension or 'без расширения'}")

    try:
        if extension == ".csv":
            return read_csv_file(path)
        return read_excel_file(path)
    except (OSError, ValueError, ImportError, BadZipFile, SyntaxError, KeyError) as error:
        raise ValueError(f"Не удалось прочитать файл {path}: {error}") from error


def analyze_dataframe(df, report=print):
    rows, columns = df.shape
    report("Информация о таблице")
    report(f"Строк: {rows}")
    report(f"Столбцов: {columns}")
    report("\nНазвания столбцов:")
    report(df.columns.tolist())
    report("\nТипы данных:")
    report(df.dtypes)
    report(f"\nПустых ячеек: {df.isna().sum().sum()}")


def validate_min_price(min_price):
    if isinstance(min_price, bool):
        raise ValueError("Минимальная цена должна быть числом не меньше нуля.")
    try:
        price = float(min_price)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("Минимальная цена должна быть числом не меньше нуля.") from error

    if not math.isfinite(price) or price < 0:
        raise ValueError("Минимальная цена должна быть конечным числом не меньше нуля.")
    return price


def validate_prices(df):
    if "Цена" not in df.columns:
        raise ValueError("В таблице отсутствует столбец «Цена».")

    prices = df["Цена"]
    missing = prices.isna() | prices.astype("string").str.strip().eq("").fillna(False)
    if missing.any():
        raise ValueError(f"В столбце «Цена» есть пустые значения: {missing.sum()}.")

    numeric_prices = pd.to_numeric(prices, errors="coerce")
    invalid = numeric_prices.isna() | numeric_prices.isin([float("inf"), float("-inf")])
    if invalid.any():
        examples = prices[invalid].head(3).tolist()
        raise ValueError(f"В столбце «Цена» есть некорректные значения: {examples}.")

    return numeric_prices


def filter_by_price(df, min_price):
    min_price = validate_min_price(min_price)
    prices = validate_prices(df)
    return df.loc[prices > min_price].copy()


def save_file(df, path):
    path = Path(path)
    extension = path.suffix.lower()

    if extension not in (".csv", ".xlsx"):
        raise ValueError(f"Неподдерживаемый формат файла: {extension or 'без расширения'}")

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if extension == ".csv":
            df.to_csv(path, index=False, encoding="utf-8-sig")
        else:
            df.to_excel(path, index=False)
    except (OSError, ValueError, ImportError) as error:
        raise ValueError(f"Не удалось сохранить файл {path}: {error}") from error


def clean_dataframe(df, report=print):
    rows_before = len(df)
    cleaned_df = df.dropna().copy()
    rows_after = len(cleaned_df)

    report(f"Удалено строк: {rows_before - rows_after}")
    return cleaned_df


def remove_duplicates(df, report=print):
    rows_before = len(df)
    unique_df = df.drop_duplicates(keep="first").copy()
    removed = rows_before - len(unique_df)

    report(f"Удалено дубликатов: {removed}")
    return unique_df


def process_file(input_path, output_path, min_price=None, report=print):
    df = read_file(input_path)
    source = Path(input_path)
    destination = Path(output_path)
    if source.resolve() == destination.resolve() or (
        destination.exists() and source.samefile(destination)
    ):
        raise ValueError("Путь результата совпадает с исходным файлом. Выберите другой путь.")

    if min_price is not None:
        min_price = validate_min_price(min_price)
        validate_prices(df)

    analyze_dataframe(df, report=report)
    rows_before = len(df)
    cleaned_df = clean_dataframe(df, report=report)
    unique_df = remove_duplicates(cleaned_df, report=report)

    result = unique_df
    if min_price is not None:
        result = filter_by_price(unique_df, min_price)

    save_file(result, output_path)

    report("\nСтатистика обработки:")
    report(f"Исходных строк: {rows_before}")
    report(f"Удалено строк с пропусками: {rows_before - len(cleaned_df)}")
    report(f"Удалено дубликатов: {len(cleaned_df) - len(unique_df)}")
    report(f"Отсеяно по цене: {len(unique_df) - len(result)}")
    report(f"Итоговых строк: {len(result)}")
    report(f"Результат сохранён: {output_path}")

    return result


def create_parser():
    parser = argparse.ArgumentParser(description="Обработка CSV и Excel-файлов.")
    parser.add_argument("--input", required=True, help="Путь к исходному CSV или XLSX")
    parser.add_argument("--output", required=True, help="Путь к результату CSV или XLSX")
    parser.add_argument(
        "--min-price",
        type=validate_min_price,
        help="Минимальная цена. Без параметра фильтрация отключена.",
    )
    return parser


def main():
    args = create_parser().parse_args()
    try:
        process_file(args.input, args.output, args.min_price)
    except (ValueError, OSError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
