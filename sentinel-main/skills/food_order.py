import requests

MUNCHMATE_URL = "http://127.0.0.1:8000"
API_KEY = "munchmate-secret-123"

def place_food_order(items, payment_method, address):
    try:
        response = requests.post(
            f"{MUNCHMATE_URL}/order",
            json={
                "items": items,
                "payment_method": payment_method,
                "address": address
            },
            headers={
                "x-api-key": API_KEY
            }
        )

        return response.json()

    except Exception as e:
        return {"error": str(e)}