"""Read-heavy, authenticated workload against a test database, never production."""
import os
from locust import HttpUser, between, task


class FitnessUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        # A shared, pre-issued test token avoids benchmarking PBKDF2 login cost.
        token = os.environ.get("LOAD_TEST_TOKEN")
        if not token:
            raise RuntimeError("Set LOAD_TEST_TOKEN from /auth/login before starting Locust")
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    @task(3)
    def clients(self):
        self.client.get("/clients?limit=50", name="GET /clients")

    @task(2)
    def sessions(self):
        self.client.get("/sessions?limit=50", name="GET /sessions")

    @task(1)
    def search(self):
        self.client.get("/clients", params={"q": "Алия"}, name="GET /clients search")

    @task(1)
    def statistics(self):
        self.client.get("/stats", name="GET /stats")
