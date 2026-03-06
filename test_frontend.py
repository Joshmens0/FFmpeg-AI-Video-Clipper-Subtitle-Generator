from fastapi.testclient import TestClient
from server import app
import os

client = TestClient(app)

def test_frontend_routes():
    # Test Root (should be index.html)
    response = client.get("/")
    assert response.status_code == 200
    assert "Bata Clipper" in response.text
    print("Root (index.html) verified.")

    # Test Static CSS
    response = client.get("/static/style.css")
    assert response.status_code == 200
    assert ":root" in response.text
    print("Static CSS verified.")

    # Test Static JS
    response = client.get("/static/script.js")
    assert response.status_code == 200
    assert "addEventListener" in response.text
    print("Static JS verified.")

if __name__ == "__main__":
    try:
        test_frontend_routes()
        print("\nSUCCESS: Frontend routes verified.")
    except Exception as e:
        print(f"\nFAILURE: {e}")
