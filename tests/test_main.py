from unittest.mock import MagicMock, call, patch

import pytest

from main import CurrencyConverterApp


@pytest.fixture
def app():
    app = MagicMock()
    app.loan_var.get.return_value = "100000"
    app.loan_time_var.get.return_value = "12"
    app.annual_interest_var.get.return_value = "12"
    app.target_var.get.return_value = "USD"
    app.monthly_payment = None
    app.is_loan_invalid = CurrencyConverterApp.is_loan_invalid.__get__(app)
    return app


def test_calculate_loan_success(app):
    CurrencyConverterApp.calculate_loan(app)
    assert app.monthly_payment == pytest.approx(8884.878868)
    app.monthly_label.config.assert_called_once_with(
        text="Ежемесячный платёж: 8884.88 RUB"
    )
    app.loan_sum_label.config.assert_called_once_with(
        text="Сумма всех платежей: 106618.55 RUB"
    )
    app.interest_label.config.assert_called_once_with(
        text="Начисленные проценты: 6618.55 RUB"
    )
    app.log.assert_called_once_with("Кредит рассчитан")


def test_calculate_loan_invalid_loan_amount(app):
    app.loan_var.get.return_value = "-1000"
    CurrencyConverterApp.calculate_loan(app)
    assert app.monthly_payment is None
    app.log.assert_called_once_with("Сумма кредита должна быть больше 0")
    app.monthly_label.config.assert_not_called()


def test_convert_success(app):
    app.monthly_payment = 9000.0
    with patch("main.get_saved_rate", return_value=90.0) as get_rate:
        CurrencyConverterApp.convert(app)
    get_rate.assert_called_once_with("USD")
    app.result_label.config.assert_called_once_with(text="Результат: 100.00 USD")
    app.log.assert_called_once_with("Конвертация в USD выполнена")


def test_convert_none_rate(app):
    app.monthly_payment = 9000.0
    with patch("main.get_saved_rate", return_value=None):
        CurrencyConverterApp.convert(app)
    app.result_label.config.assert_not_called()
    app.log.assert_called_once_with("Курс валюты не найден. Обновите курсы.")


def test_convert_exception(app):
    app.monthly_payment = 9000.0
    with patch("main.get_saved_rate", side_effect=Exception("DB error")):
        CurrencyConverterApp.convert(app)
    app.log.assert_called_once_with("Ошибка конвертации: DB error")
    app.result_label.config.assert_not_called()


def test_update_db_success(app):
    rates = {"USD": 90.0, "EUR": 100.0}
    with (
        patch("main.fetch_rates", return_value=rates),
        patch("main.save_rate") as save_rate,
    ):
        CurrencyConverterApp.update_db(app)
    assert save_rate.call_args_list == [call(1, "USD", 90.0), call(2, "EUR", 100.0)]
    app.target_entry.__setitem__.assert_called_once_with("values", ["USD", "EUR"])
    app.target_var.set.assert_called_once_with("USD")
    app.log.assert_called_once_with("Курсы валют обновлены и сохранены")


def test_update_db_empty_rates(app):
    with (
        patch("main.fetch_rates", return_value={}),
        patch("main.save_rate") as save_rate,
    ):
        CurrencyConverterApp.update_db(app)
    save_rate.assert_not_called()
    app.log.assert_called_once_with("Не удалось получить курсы валют")
