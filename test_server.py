from fastapi.testclient import TestClient
from server import app
import os

client = TestClient(app)

def test_read_main():
    response = client.get("/status")
    assert response.status_code == 200
    assert response.json() == {"status": "Bata Clipper is running"}
    print("Status endpoint verified.")

def test_env_loading():
    # Just check if we warned or not, strictly speaking we can't check the variable inside the process easily 
    # without modifying server.py to expose it, but we can check if the file exists.
    assert os.path.exists('.env')
    print(".env file exists.")

if __name__ == "__main__":
    try:
        test_read_main()
        test_env_loading()
        print("\nSUCCESS: Server basic verification passed.")
    except Exception as e:
        print(f"\nFAILURE: {e}")
