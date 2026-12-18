import requests

API_URL = "https://www.cbr-xml-daily.ru/daily_json.js"


def fetch_rates():
    try:
        response = requests.get(API_URL, timeout=10)
        response.raise_for_status()
        data = response.json()

        rates = {"RUB": 1.0}

        for currency in data["Valute"].values():
            rates[currency["CharCode"]] = currency["Value"] / currency["Nominal"]

        return rates

    except requests.exceptions.RequestException as e:
        print(f"Ошибка API-запроса: {e}")
        return {}

    except (KeyError, TypeError, ValueError) as e:
        print(f"Ошибка обработки данных API: {e}")
        return {}
