import time

import httpx

BASE = "http://localhost:8000"


def wait_for_api(timeout=90):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if httpx.get(f"{BASE}/health", timeout=3).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise RuntimeError("API did not become healthy in time")


def test_csv_pipeline():
    wait_for_api()
    csv = b"name,age,city\nAsha,25,Pokhara\nRam,,Kathmandu\nSita,31,\n"
    r = httpx.post(f"{BASE}/upload", files={"file": ("t.csv", csv, "text/csv")})
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    for _ in range(30):
        job = httpx.get(f"{BASE}/jobs/{job_id}").json()
        if job["status"] != "PENDING":
            break
        time.sleep(1)

    assert job["status"] == "DONE"
    assert job["result"]["rows"] == 3
    assert job["result"]["nulls"]["age"] == 1


def test_rejects_non_csv():
    wait_for_api()
    r = httpx.post(f"{BASE}/upload", files={"file": ("x.txt", b"hi", "text/plain")})
    assert r.status_code == 400