from unittest.mock import Mock, patch

import pytest
import requests

from api import API_URL, fetch_rates


@pytest.fixture
def response():
    response = Mock()
    response.json.return_value = {
        "Valute": {
            "USD": {"CharCode": "USD", "Value": 90.0, "Nominal": 1},
            "EUR": {"CharCode": "EUR", "Value": 100.0, "Nominal": 1},
            "JPY": {"CharCode": "JPY", "Value": 60.0, "Nominal": 100},
        }
    }
    return response


def test_fetch_rates_success(response):
    response.json.return_value["success"] = True
    with patch("api.requests.get", return_value=response) as get:
        assert fetch_rates() == {"RUB": 1.0, "USD": 90.0, "EUR": 100.0, "JPY": 0.6}
    get.assert_called_once_with(API_URL, timeout=10)
    response.raise_for_status.assert_called_once()


def test_fetch_rates_success_without_success_field(response):
    with patch("api.requests.get", return_value=response):
        assert fetch_rates() == {"RUB": 1.0, "USD": 90.0, "EUR": 100.0, "JPY": 0.6}


def test_fetch_rates_http_error(response):
    response.raise_for_status.side_effect = requests.exceptions.HTTPError("HTTP error")
    with patch("api.requests.get", return_value=response):
        assert fetch_rates() == {}


def test_fetch_rates_connection_error():
    with patch("api.requests.get", side_effect=requests.exceptions.ConnectionError):
        assert fetch_rates() == {}


def test_fetch_rates_timeout_error():
    with patch("api.requests.get", side_effect=requests.exceptions.Timeout):
        assert fetch_rates() == {}


def test_fetch_rates_empty_valute(response):
    response.json.return_value = {"Valute": {}}
    with patch("api.requests.get", return_value=response):
        assert fetch_rates() == {"RUB": 1.0}


def test_fetch_rates_malformed_json(response):
    response.json.side_effect = ValueError("Invalid JSON")
    with patch("api.requests.get", return_value=response):
        assert fetch_rates() == {}
    response.json.side_effect = None
    response.json.return_value = {"unexpected": {}}
    with patch("api.requests.get", return_value=response):
        assert fetch_rates() == {}


def test_fetch_rates_ssl_error():
    with patch("api.requests.get", side_effect=requests.exceptions.SSLError):
        assert fetch_rates() == {}
