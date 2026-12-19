import requests
import json

url = "https://api.daralsabaek.com/api/goldAndFundBalance/getMetalPrices"

try:
    response = requests.get(url, timeout=15)

    print("Status:", response.status_code)
    print("Response:")

    try:
        print(json.dumps(response.json(), indent=4))
    except ValueError:
        print(response.text)

except requests.RequestException as e:
    print("API Error:", e)