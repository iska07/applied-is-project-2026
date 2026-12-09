"""Run the four lab-8 workloads on a disposable local database."""
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "load"
OUT.mkdir(parents=True, exist_ok=True)
load_dotenv(ROOT / ".env")
env = os.environ.copy()
env.update(DATABASE_URL=f"sqlite:///{(OUT / 'load.db').as_posix()}", AUTO_SEED="1", SEED_DEMO="1")
flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
with (OUT / "backend.log").open("w", encoding="utf-8") as log:
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001", "--no-access-log"],
        cwd=ROOT, env=env, stdout=log, stderr=log, creationflags=flags)
    try:
        for _ in range(60):
            try:
                if requests.get("http://127.0.0.1:8001/health", timeout=1).ok:
                    break
            except requests.RequestException:
                pass
            time.sleep(1)
        else:
            raise RuntimeError("Load-test server did not start")
        login = requests.post("http://127.0.0.1:8001/auth/login", json={"username": "admin", "password": env["ADMIN_PASSWORD"]}, timeout=10)
        login.raise_for_status()
        env["LOAD_TEST_TOKEN"] = login.json()["access_token"]
        results = []
        process = psutil.Process(server.pid)
        for users, seconds in [(5, 60), (20, 120), (50, 180), (100, 180)]:
            prefix = OUT / f"users-{users}"
            with prefix.with_suffix(".log").open("w", encoding="utf-8") as locust_log:
                runner = subprocess.Popen([sys.executable, "-m", "locust", "-f", "locustfile.py", "--headless", "--host", "http://127.0.0.1:8001",
                    "-u", str(users), "-r", str(min(users, 10)), "-t", f"{seconds}s", "--csv", str(prefix), "--html", str(prefix.with_suffix('.html'))],
                    cwd=ROOT, env=env, stdout=locust_log, stderr=locust_log, creationflags=flags)
                cpu, memory = [], []
                tracked = {p.pid: p for p in [process, *process.children(recursive=True)]}
                for child in tracked.values():
                    child.cpu_percent()
                while runner.poll() is None:
                    time.sleep(1)
                    for child in process.children(recursive=True):
                        if child.pid not in tracked:
                            tracked[child.pid] = child
                            child.cpu_percent()
                    living = [child for child in tracked.values() if child.is_running()]
                    cpu.append(sum(child.cpu_percent() for child in living))
                    memory.append(sum(child.memory_info().rss for child in living) / 1024 / 1024)
                if runner.returncode:
                    raise RuntimeError(f"Locust workload {users} failed: see {prefix}.log")
            with Path(str(prefix) + "_stats.csv").open(encoding="utf-8") as handle:
                aggregate = next(row for row in csv.DictReader(handle) if row["Name"] == "Aggregated")
            result = {"users": users, "seconds": seconds, "requests": int(aggregate["Request Count"]), "failures": int(aggregate["Failure Count"]),
                "average_ms": round(float(aggregate["Average Response Time"]), 2), "p95_ms": float(aggregate["95%"]),
                "requests_per_second": round(float(aggregate["Requests/s"]), 2), "backend_cpu_average_percent": round(sum(cpu) / len(cpu), 2),
                "backend_rss_peak_mb": round(max(memory), 2)}
            results.append(result)
            (OUT / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(result), flush=True)
    finally:
        server.terminate()
        try:
            server.wait(timeout=15)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
