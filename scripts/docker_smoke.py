"""Smoke-test deployed containers and persistence across docker compose down/up."""
import sys
from dotenv import dotenv_values
import requests

base = "http://127.0.0.1:8000"
assert requests.get(f"{base}/health", timeout=5).json()["status"] == "ok"
assert requests.get("http://127.0.0.1:8501/_stcore/health", timeout=5).ok
password = dotenv_values(".env")["ADMIN_PASSWORD"]
login = requests.post(f"{base}/auth/login", json={"username": "admin", "password": password}, timeout=10)
login.raise_for_status()
headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
if sys.argv[1] == "create":
    result = requests.post(f"{base}/clients", headers=headers, json={"name": "Docker Persistence Check", "email": "docker-check@example.com", "phone": "+77000000999"}, timeout=5)
    assert result.status_code == 201, result.status_code
else:
    rows = requests.get(f"{base}/clients", params={"q": "Docker Persistence Check"}, headers=headers, timeout=5).json()
    assert len(rows) == 1, "Named volume did not retain the record"
    assert requests.delete(f"{base}/clients/{rows[0]['id']}", headers=headers, timeout=5).status_code == 204
requests.post(f"{base}/auth/logout", headers=headers, timeout=5).raise_for_status()
print("Container smoke check passed:", sys.argv[1])
