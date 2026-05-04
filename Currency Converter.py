import tkinter as tk
from tkinter import ttk, messagebox
import requests
import json
import os
from datetime import datetime
from threading import Thread

# Файл для хранения истории
HISTORY_FILE = "conversion_history.json"

# ВСТАВЬТЕ СВОЙ API-КЛЮЧ (бесплатный, с https://app.exchangerate-api.com)
API_KEY = "ed425364573391839dab9cb7"  # замените на реальный ключ
BASE_URL = "https://v6.exchangerate-api.com/v6/"

class CurrencyConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("1050x550")
        self.root.resizable(True, True)

        # Загрузка истории
        self.history = self.load_history()

        # Список популярных валют (можно расширить)
        self.currencies = [
            "USD", "EUR", "GBP", "JPY", "CNY", "RUB", "CHF", "CAD", "AUD", "INR",
            "BRL", "ZAR", "TRY", "MXN", "SGD", "NZD", "NOK", "SEK", "PLN", "HKD"
        ]

        # Создание интерфейса
        self.create_widgets()
        self.refresh_history_table()

    def create_widgets(self):
        # Рамка конвертации
        conv_frame = ttk.LabelFrame(self.root, text="Конвертация валют", padding=10)
        conv_frame.pack(fill="x", padx=10, pady=5)

        # Сумма
        ttk.Label(conv_frame, text="Сумма:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.amount_entry = ttk.Entry(conv_frame, width=15)
        self.amount_entry.grid(row=0, column=1, padx=5, pady=5)
        self.amount_entry.insert(0, "1.0")

        # Из валюты
        ttk.Label(conv_frame, text="Из валюты:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.from_currency = tk.StringVar(value="USD")
        self.from_combo = ttk.Combobox(conv_frame, textvariable=self.from_currency, values=self.currencies, width=10)
        self.from_combo.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        # В валюту
        ttk.Label(conv_frame, text="В валюту:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.to_currency = tk.StringVar(value="EUR")
        self.to_combo = ttk.Combobox(conv_frame, textvariable=self.to_currency, values=self.currencies, width=10)
        self.to_combo.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        # Кнопка конвертации
        self.convert_btn = ttk.Button(conv_frame, text="Конвертировать", command=self.convert_thread)
        self.convert_btn.grid(row=3, column=0, columnspan=2, pady=10)

        # Результат
        self.result_var = tk.StringVar()
        self.result_label = ttk.Label(conv_frame, textvariable=self.result_var, font=("Arial", 12, "bold"))
        self.result_label.grid(row=4, column=0, columnspan=2, pady=5)

        # Рамка истории
        history_frame = ttk.LabelFrame(self.root, text="История конвертаций", padding=10)
        history_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Таблица истории
        columns = ("amount", "from_curr", "to_curr", "result", "date")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=10)
        self.history_tree.heading("amount", text="Сумма")
        self.history_tree.heading("from_curr", text="Из")
        self.history_tree.heading("to_curr", text="В")
        self.history_tree.heading("result", text="Результат")
        self.history_tree.heading("date", text="Дата/время")
        self.history_tree.column("amount", width=80)
        self.history_tree.column("from_curr", width=60)
        self.history_tree.column("to_curr", width=60)
        self.history_tree.column("result", width=150)
        self.history_tree.column("date", width=150)

        scroll_y = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scroll_y.set)
        self.history_tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        # Кнопки управления историей
        btn_frame = ttk.Frame(history_frame)
        btn_frame.pack(pady=5)
        self.save_btn = ttk.Button(btn_frame, text="Сохранить историю в JSON", command=self.save_history_to_file)
        self.save_btn.pack(side="left", padx=5)
        self.load_btn = ttk.Button(btn_frame, text="Загрузить историю из JSON", command=self.load_history_from_file)
        self.load_btn.pack(side="left", padx=5)
        self.clear_btn = ttk.Button(btn_frame, text="Очистить историю", command=self.clear_history)
        self.clear_btn.pack(side="left", padx=5)

        # Статусная строка
        self.status_label = ttk.Label(self.root, text="Готов", relief="sunken", anchor="w")
        self.status_label.pack(fill="x", padx=10, pady=5)

    def convert_thread(self):
        amount_str = self.amount_entry.get().strip()
        try:
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showerror("Ошибка", "Сумма должна быть положительным числом.")
                return
        except ValueError:
            messagebox.showerror("Ошибка", "Введите корректное число в поле суммы.")
            return

        from_curr = self.from_currency.get().upper()
        to_curr = self.to_currency.get().upper()
        if from_curr == to_curr:
            self.result_var.set(f"{amount} {from_curr} = {amount} {to_curr}")
            self.add_to_history(amount, from_curr, to_curr, amount)
            return

        self.convert_btn.config(state="disabled", text="Конвертирую...")
        self.status_label.config(text="Запрос к API...")

        thread = Thread(target=self.convert, args=(amount, from_curr, to_curr))
        thread.daemon = True
        thread.start()

    def convert(self, amount, from_curr, to_curr):
        """Выполняет запрос к exchangerate-api.com с API-ключом."""
        url = f"{BASE_URL}{API_KEY}/pair/{from_curr}/{to_curr}/{amount}"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            if data.get("result") == "success":
                converted = data["conversion_result"]
                self.root.after(0, lambda: self.result_var.set(f"{amount} {from_curr} = {converted:.2f} {to_curr}"))
                self.root.after(0, lambda: self.add_to_history(amount, from_curr, to_curr, converted))
                self.root.after(0, lambda: self.status_label.config(text="Готов"))
            else:
                error_msg = data.get("error-type", "Неизвестная ошибка")
                self.root.after(0, lambda: messagebox.showerror("Ошибка API", f"Ошибка: {error_msg}"))
                self.root.after(0, lambda: self.status_label.config(text="Ошибка конвертации"))
        except requests.exceptions.RequestException as e:
            self.root.after(0, lambda: messagebox.showerror("Ошибка сети", f"Не удалось подключиться к API:\n{e}"))
            self.root.after(0, lambda: self.status_label.config(text="Ошибка сети"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
            self.root.after(0, lambda: self.status_label.config(text="Ошибка"))
        finally:
            self.root.after(0, lambda: self.convert_btn.config(state="normal", text="Конвертировать"))

    def add_to_history(self, amount, from_curr, to_curr, result):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            "amount": amount,
            "from_currency": from_curr,
            "to_currency": to_curr,
            "result": round(result, 4),
            "date": timestamp
        }
        self.history.append(entry)
        self.save_history_to_file()
        self.refresh_history_table()

    def refresh_history_table(self):
        for row in self.history_tree.get_children():
            self.history_tree.delete(row)
        for entry in reversed(self.history):
            self.history_tree.insert("", tk.END, values=(
                entry["amount"], entry["from_currency"], entry["to_currency"],
                entry["result"], entry["date"]
            ))

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def save_history_to_file(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=4)
            self.status_label.config(text="История сохранена")
        except Exception as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    def load_history_from_file(self):
        if not os.path.exists(HISTORY_FILE):
            messagebox.showwarning("Загрузка", "Файл истории не найден.")
            return
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                self.history = json.load(f)
            self.refresh_history_table()
            self.status_label.config(text="История загружена")
        except Exception as e:
            messagebox.showerror("Ошибка загрузки", str(e))

    def clear_history(self):
        if messagebox.askyesno("Подтверждение", "Вы действительно хотите очистить всю историю?"):
            self.history = []
            self.save_history_to_file()
            self.refresh_history_table()
            self.status_label.config(text="История очищена")


if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverter(root)
    root.mainloop()