import tkinter as tk
from tkinter import ttk
from db import init_db, save_rate, get_saved_rate
from api import fetch_rates


class CurrencyConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Кредитный калькулятор")
        self.geometry("500x600")

        self.loan_var = tk.StringVar()
        self.loan_time_var = tk.StringVar()
        self.annual_interest_var = tk.StringVar()
        self.base_var = tk.StringVar(value="RUB")
        self.target_var = tk.StringVar(value="USD")

        self.monthly_payment = None

        self.create_widgets()
        init_db()
        self.update_db()

    def create_widgets(self):
        ttk.Label(self, text="Сумма кредита (RUB):").pack(pady=5)
        ttk.Entry(self, textvariable=self.loan_var).pack()

        ttk.Label(self, text="Срок кредита (месяцы):").pack(pady=5)
        ttk.Entry(self, textvariable=self.loan_time_var).pack()

        ttk.Label(self, text="Процентная ставка (% годовых):").pack(pady=5)
        ttk.Entry(self, textvariable=self.annual_interest_var).pack()

        ttk.Button(self, text="Рассчитать", command=self.calculate_loan).pack(pady=10)

        self.monthly_label = ttk.Label(self, text="Ежемесячный платёж: 0 RUB")
        self.monthly_label.pack(pady=5)

        self.loan_sum_label = ttk.Label(self, text="Сумма всех платежей: 0 RUB")
        self.loan_sum_label.pack(pady=5)

        self.interest_label = ttk.Label(self, text="Начисленные проценты: 0 RUB")
        self.interest_label.pack(pady=5)

        ttk.Label(self, text="Базовая валюта:").pack(pady=5)
        ttk.Label(self, textvariable=self.base_var).pack()

        ttk.Label(self, text="Целевая валюта:").pack(pady=5)
        self.target_entry = ttk.Combobox(
            self, textvariable=self.target_var, values=["USD", "EUR"], state="readonly"
        )
        self.target_entry.pack()

        ttk.Button(self, text="Конвертировать", command=self.convert).pack(pady=10)

        self.result_label = ttk.Label(self, text="Результат конвертации: ")
        self.result_label.pack(pady=5)

        ttk.Button(self, text="Обновить курсы", command=self.update_db).pack(pady=10)

        ttk.Label(self, text="Лог действий:").pack(pady=5)
        self.log_text = tk.Text(self, height=10, width=55)
        self.log_text.pack(pady=5)

    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def is_loan_invalid(self, value, message):
        if value <= 0:
            self.log(message)
            return True
        return False

    def calculate_loan(self):
        try:
            loan = float(self.loan_var.get().replace(",", "."))
            months = int(self.loan_time_var.get())
            annual_interest = float(self.annual_interest_var.get().replace(",", "."))

            if self.is_loan_invalid(loan, "Сумма кредита должна быть больше 0"):
                return

            if self.is_loan_invalid(months, "Срок кредита должен быть больше 0"):
                return

            if self.is_loan_invalid(
                annual_interest, "Процентная ставка должна быть больше 0"
            ):
                return

            monthly_rate = annual_interest / 100 / 12

            monthly_payment = (
                loan
                * monthly_rate
                * (1 + monthly_rate) ** months
                / ((1 + monthly_rate) ** months - 1)
            )

            total_payment = monthly_payment * months
            interest = total_payment - loan

            self.monthly_payment = monthly_payment

            self.monthly_label.config(
                text=f"Ежемесячный платёж: {monthly_payment:.2f} RUB"
            )
            self.loan_sum_label.config(
                text=f"Сумма всех платежей: {total_payment:.2f} RUB"
            )
            self.interest_label.config(text=f"Начисленные проценты: {interest:.2f} RUB")

            self.log("Кредит рассчитан")

        except ValueError:
            self.log("Ошибка: введите корректные числовые значения")

    def convert(self):
        if self.monthly_payment is None:
            self.log("Сначала рассчитайте кредит")
            return

        target_currency = self.target_var.get()

        if not target_currency:
            self.log("Выберите целевую валюту")
            return

        try:
            rate = get_saved_rate(target_currency)

            if rate is None or rate <= 0:
                self.log("Курс валюты не найден. Обновите курсы.")
                return

            converted = self.monthly_payment / rate

            self.result_label.config(
                text=f"Результат: {converted:.2f} {target_currency}"
            )

            self.log(f"Конвертация в {target_currency} выполнена")
        except Exception as e:
            self.log(f"Ошибка конвертации: {e}")

    def update_db(self):
        try:
            rates = fetch_rates()

            if not rates:
                self.log("Не удалось получить курсы валют")
                return

            save_rate(1, "USD", rates["USD"])
            save_rate(2, "EUR", rates["EUR"])

            self.target_entry["values"] = ["USD", "EUR"]
            self.target_var.set("USD")

            self.log("Курсы валют обновлены и сохранены")

        except Exception as e:
            self.log(f"Ошибка обновления курсов: {e}")


if __name__ == "__main__":
    app = CurrencyConverterApp()
    app.mainloop()
