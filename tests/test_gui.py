import time
import tkinter as tk

import pandas as pd
import pytest

from gui import ExcelAssistant
from main import save_file


@pytest.fixture
def app():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk display is unavailable")
    root.withdraw()
    application = ExcelAssistant(root)
    yield application
    root.destroy()


def wait_for_result(app):
    deadline = time.monotonic() + 15
    while app.busy and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.02)
    assert not app.busy, "GUI processing timed out"
    app.root.update()


@pytest.mark.parametrize("extension, price, expected", [
    (".csv", "3000", 1),
    (".xlsx", "", 2),
])
def test_gui_processing(app, tmp_path, monkeypatch, extension, price, expected):
    source = tmp_path / ("input" + extension)
    output = tmp_path / "out.xlsx"
    save_file(pd.DataFrame({"Цена": [1500, 5000]}), source)
    monkeypatch.setattr("gui.filedialog.askopenfilename", lambda **kwargs: str(source))
    monkeypatch.setattr("gui.filedialog.asksaveasfilename", lambda **kwargs: str(output))
    app.choose_input()
    app.choose_output()
    app.min_price.set(price)
    app.start_processing()
    app.start_processing()
    wait_for_result(app)
    assert len(pd.read_excel(output)) == expected
    assert "Готово" in app.status.get()


def test_gui_errors(app, tmp_path):
    app.start_processing()
    assert "Ошибка" in app.log.get("1.0", "end")
    source = tmp_path / "input.csv"
    save_file(pd.DataFrame({"Цена": [100]}), source)
    app.input_path.set(str(source))
    app.output_path.set(str(source))
    app.min_price.set("-1")
    app.start_processing()
    assert not app.busy
    app.min_price.set("")
    app.start_processing()
    wait_for_result(app)
    assert "Ошибка" in app.log.get("1.0", "end")

def test_gui_remains_responsive(app, tmp_path, monkeypatch):
    import threading

    source = tmp_path / "input.csv"
    save_file(pd.DataFrame({"Цена": [100]}), source)
    app.input_path.set(str(source))
    app.output_path.set(str(tmp_path / "out.csv"))
    event = threading.Event()

    def slow_process(*args, **kwargs):
        if not event.wait(5):
            raise ValueError("Interface did not respond")
        return pd.DataFrame({"Цена": [100]})

    monkeypatch.setattr("gui.process_file", slow_process)
    app.root.after(0, event.set)
    app.start_processing()
    assert app.busy
    wait_for_result(app)
    assert event.is_set()
    assert "Готово" in app.status.get()

def test_gui_entry_point(monkeypatch):
    import runpy
    from pathlib import Path
    import gui

    try:
        probe = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk display is unavailable")
    probe.destroy()
    original_mainloop = tk.Tk.mainloop
    started = []

    def close_automatically(root):
        started.append(True)
        root.after(100, root.destroy)
        original_mainloop(root)

    monkeypatch.setattr(tk.Tk, "mainloop", close_automatically)
    runpy.run_path(str(Path(gui.__file__)), run_name="__main__")
    assert started == [True]

def test_worker_error_is_displayed(app, tmp_path, monkeypatch):
    source = tmp_path / "input.csv"
    save_file(pd.DataFrame({"Цена": [100]}), source)
    app.input_path.set(str(source))
    app.output_path.set(str(tmp_path / "out.csv"))

    def fail(*args, **kwargs):
        raise RuntimeError("worker failure")

    monkeypatch.setattr("gui.process_file", fail)
    app.start_processing()
    wait_for_result(app)
    assert "worker failure" in app.log.get("1.0", "end")
    assert app.run_button.instate(["!disabled"])


def test_worker_does_not_redirect_stdout(app, tmp_path, monkeypatch, capsys):
    import threading

    source = tmp_path / "input.csv"
    save_file(pd.DataFrame({"Цена": [100]}), source)
    app.input_path.set(str(source))
    app.output_path.set(str(tmp_path / "out.csv"))
    started = threading.Event()
    release = threading.Event()

    def slow_process(*args, report, **kwargs):
        report("worker message")
        started.set()
        if not release.wait(5):
            raise ValueError("Worker timed out")
        return pd.DataFrame({"Цена": [100]})

    monkeypatch.setattr("gui.process_file", slow_process)
    app.start_processing()
    try:
        assert started.wait(5)
        print("main thread message")
        assert "main thread message" in capsys.readouterr().out
    finally:
        release.set()
        wait_for_result(app)
    assert "worker message" in app.log.get("1.0", "end")
    assert "main thread message" not in app.log.get("1.0", "end")


def test_gui_uses_shared_processor():
    import gui
    import main

    assert gui.process_file is main.process_file
