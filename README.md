# Excel Assistant

Excel Assistant is a Python application for reading, analyzing,
cleaning, and processing CSV and Excel (.xlsx) files.

It provides a graphical user interface and a command-line interface
for working with tabular data.

## Features

- Read CSV and XLSX files.
- Analyze table structure, column data types, and missing values.
- Remove rows containing missing values.
- Remove duplicate rows.
- Filter records by a minimum price.
- Save processed data to CSV and XLSX files.
- Use a graphical user interface.
- Run processing tasks from the command line.
- Validate input data and handle common file errors.

## Technologies

- **Python** — application language.
- **pandas** — table analysis and data processing.
- **openpyxl** — reading and writing Excel workbooks.
- **Tkinter** — graphical user interface.
- **argparse** — command-line arguments.
- **pytest** — automated testing.

## Project Structure

```text
Excel Assistant/
├── data/
│   ├── product.csv
│   └── product.xlsx
├── output/
├── tests/
│   ├── test_cli.py
│   ├── test_gui.py
│   └── test_processing.py
├── gui.py
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```

- `data/` contains sample input files.
- `output/` contains generated files. It is created automatically when processed files are saved to it.
- `tests/` contains automated tests.
- `main.py` contains the processing logic and CLI.
- `gui.py` contains the graphical interface.

## Installation on Windows

### 1. Install Python

Install Python 3 for Windows with the Python launcher and
Tkinter support.

### 2. Open the project folder

Open PowerShell in the root directory of the project.

### 3. Create a virtual environment

```powershell
py -m venv venv
```

### 4. Install dependencies

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Running the GUI

Start the graphical interface with

```powershell
.\venv\Scripts\python.exe gui.py
```

In the application

1. Select an input CSV or XLSX file.
2. Select the output file and its format.
3. Optionally enter a minimum price.
4. Click the processing button.

Leave the price field empty to disable price filtering.

Processing messages and errors appear in the application window.

## Using the Command Line

### Process a file with price filtering

```powershell
.\venv\Scripts\python.exe main.py --input data/product.csv --output output/result.xlsx --min-price 3000
```

This example keeps rows with a price greater than 3000.

### Process a file without price filtering

```powershell
.\venv\Scripts\python.exe main.py --input data/product.xlsx --output output/result.csv
```

Rows with missing values and duplicate rows are still removed.

### Show available arguments

```powershell
.\venv\Scripts\python.exe main.py --help
```

### Command-line arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `--input` | Yes | Path to the input CSV or XLSX file |
| `--output` | Yes | Path to the output CSV or XLSX file |
| `--min-price` | No | Minimum price for filtering |

Price filtering requires a column named `Цена` with valid
numeric values. The minimum price must be non-negative.

## Sample Data

Sample files are located in the `data/` directory.

- `product.csv` — example product data in CSV format.
- `product.xlsx` — the same example data in Excel format.

The sample tables contain product names, prices, and quantities.

## Running Tests

Install pytest in the virtual environment

```powershell
.\venv\Scripts\python.exe -m pip install pytest
```

Run the test suite from the project root

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

The tests cover file processing, validation, CLI behavior,
and GUI behavior.

GUI tests require an available Tkinter display.

## Notes

- Supported file formats are CSV and XLSX.
- CSV output is saved using UTF-8 with a BOM.
- The input file cannot be used as the output file.
- Existing output files may be overwritten. Choose a new
  output path to preserve previous results.
