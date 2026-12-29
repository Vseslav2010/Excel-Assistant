import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from main import process_file, validate_min_price


class ExcelAssistant:
    def __init__(self, root):
        self.root = root
        self.root.title("Excel Assistant")
        self.root.minsize(580, 620)
        self.root.geometry("740x700")
        self.root.configure(background="#1E1E1E")
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.min_price = tk.StringVar()
        self.status = tk.StringVar(value="Выберите файлы для обработки.")
        self.results = queue.Queue()
        self.busy = False

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("App.TFrame", background="#1E1E1E")
        style.configure("Card.TFrame", background="#252526", relief="solid", borderwidth=1)
        style.configure("Title.TLabel", background="#1E1E1E", foreground="#D4D4D4",
                        font=("Segoe UI", 22, "bold"))
        style.configure("Subtitle.TLabel", background="#1E1E1E", foreground="#9DA0A5",
                        font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background="#252526", foreground="#D4D4D4",
                        font=("Segoe UI", 11, "bold"))
        style.configure("CardHint.TLabel", background="#252526", foreground="#9DA0A5",
                        font=("Segoe UI", 10))
        style.configure("Dark.TEntry", fieldbackground="#1E1E1E", foreground="#D4D4D4",
                        bordercolor="#454545", lightcolor="#454545", darkcolor="#454545",
                        padding=7, font=("Segoe UI", 10))
        style.map("Dark.TEntry", fieldbackground=[("readonly", "#1E1E1E")],
                  foreground=[("readonly", "#D4D4D4")],
                  bordercolor=[("focus", "#007ACC")])
        style.configure("Dark.TButton", background="#333337", foreground="#D4D4D4",
                        bordercolor="#454545", padding=(12, 7), font=("Segoe UI", 10))
        style.map("Dark.TButton",
                  background=[("disabled", "#292929"), ("pressed", "#414145"),
                              ("active", "#404044")],
                  foreground=[("disabled", "#777777")])
        style.configure("Accent.TButton", background="#007ACC", foreground="#FFFFFF",
                        bordercolor="#007ACC", padding=(18, 9), font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton",
                  background=[("disabled", "#333337"), ("pressed", "#005A9E"),
                              ("active", "#1689D5")],
                  foreground=[("disabled", "#888888"), ("!disabled", "#FFFFFF")])

        frame = ttk.Frame(root, style="App.TFrame", padding=20)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(6, weight=1)

        ttk.Label(frame, text="Excel Assistant", style="Title.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(frame, text="Обработка CSV и Excel", style="Subtitle.TLabel").grid(
            row=1, column=0, sticky="w", pady=(2, 14)
        )

        source_card = ttk.Frame(frame, style="Card.TFrame", padding=12)
        source_card.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        source_card.columnconfigure(0, weight=1)
        ttk.Label(source_card, text="Исходный файл", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6)
        )
        ttk.Entry(source_card, textvariable=self.input_path, state="readonly",
                  style="Dark.TEntry").grid(row=1, column=0, sticky="ew")
        ttk.Button(source_card, text="Выбрать", command=self.choose_input,
                   style="Dark.TButton").grid(row=1, column=1, padx=(10, 0))

        output_card = ttk.Frame(frame, style="Card.TFrame", padding=12)
        output_card.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        output_card.columnconfigure(0, weight=1)
        ttk.Label(output_card, text="Место сохранения", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6)
        )
        ttk.Entry(output_card, textvariable=self.output_path, state="readonly",
                  style="Dark.TEntry").grid(row=1, column=0, sticky="ew")
        ttk.Button(output_card, text="Сохранить как", command=self.choose_output,
                   style="Dark.TButton").grid(row=1, column=1, padx=(10, 0))

        filter_card = ttk.Frame(frame, style="Card.TFrame", padding=12)
        filter_card.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        filter_card.columnconfigure(0, weight=1)
        ttk.Label(filter_card, text="Фильтр по цене", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6)
        )
        ttk.Entry(filter_card, textvariable=self.min_price, style="Dark.TEntry").grid(
            row=1, column=0, sticky="ew"
        )
        ttk.Label(filter_card, text="Цена больше · пусто — без фильтра",
                  style="CardHint.TLabel").grid(row=2, column=0, sticky="w", pady=(5, 0))

        actions = ttk.Frame(frame, style="App.TFrame")
        actions.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        self.run_button = ttk.Button(actions, text="Обработать файл",
                                     command=self.start_processing, style="Accent.TButton")
        self.run_button.pack(side="left")

        result_card = ttk.Frame(frame, style="Card.TFrame", padding=12)
        result_card.grid(row=6, column=0, sticky="nsew")
        result_card.columnconfigure(0, weight=1)
        result_card.rowconfigure(1, weight=1)
        ttk.Label(result_card, text="Результат и сообщения", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.log = tk.Text(result_card, width=20, height=3, wrap="word", state="disabled",
                           background="#1E1E1E", foreground="#D4D4D4",
                           insertbackground="#D4D4D4", selectbackground="#264F78",
                           relief="flat", borderwidth=0, padx=10, pady=8,
                           font=("Consolas", 10))
        self.log.grid(row=1, column=0, sticky="nsew")
        ttk.Label(result_card, textvariable=self.status, style="CardHint.TLabel").grid(
            row=2, column=0, sticky="w", pady=(8, 0)
        )
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def choose_input(self):
        path = filedialog.askopenfilename(
            title="Выберите исходный файл",
            filetypes=[("CSV и Excel", "*.csv *.xlsx"), ("CSV", "*.csv"), ("Excel", "*.xlsx")],
        )
        if path:
            self.input_path.set(path)

    def choose_output(self):
        path = filedialog.asksaveasfilename(
            title="Выберите файл результата",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx"), ("CSV", "*.csv")],
        )
        if path:
            self.output_path.set(path)

    def show_log(self, text):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", text)
        self.log.configure(state="disabled")

    def start_processing(self):
        if self.busy:
            return

        input_path = self.input_path.get()
        output_path = self.output_path.get()
        price_text = self.min_price.get().strip()
        try:
            if not input_path or not Path(input_path).is_file():
                raise ValueError("Выберите существующий исходный файл.")
            if not output_path or Path(output_path).suffix.lower() not in (".csv", ".xlsx"):
                raise ValueError("Выберите путь результата с расширением .csv или .xlsx.")
            price = validate_min_price(price_text) if price_text else None
        except (ValueError, OSError) as error:
            self.status.set("Проверьте параметры.")
            self.show_log(f"Ошибка: {error}")
            return

        self.busy = True
        self.run_button.configure(state="disabled")
        self.status.set("Обработка…")
        self.show_log("Обработка файла…")
        threading.Thread(
            target=self.process_in_background,
            args=(input_path, output_path, price),
            daemon=True,
        ).start()
        self.root.after(100, self.check_result)

    def process_in_background(self, input_path, output_path, price):
        messages = []
        try:
            result = process_file(
                input_path, output_path, price,
                report=lambda message: messages.append(str(message)),
            )
            self.results.put((True, "\n".join(messages), len(result)))
        except Exception as error:
            messages.append(f"Ошибка: {error}")
            self.results.put((False, "\n".join(messages), 0))

    def check_result(self):
        try:
            success, text, count = self.results.get_nowait()
        except queue.Empty:
            self.root.after(100, self.check_result)
            return

        self.busy = False
        self.run_button.configure(state="normal")
        self.show_log(text)
        if success:
            self.status.set(f"Готово. Сохранено строк: {count}.")
        else:
            self.status.set("Обработка завершилась с ошибкой.")

    def close(self):
        if self.busy:
            messagebox.showinfo("Excel Assistant", "Дождитесь завершения обработки.")
            return
        self.root.destroy()


def main():
    root = tk.Tk()
    ExcelAssistant(root)
    root.mainloop()


if __name__ == "__main__":
    main()
