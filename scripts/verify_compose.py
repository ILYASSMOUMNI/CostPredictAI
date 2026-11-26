"""Verify the local demonstration deployment using a temporary operator session."""

import json
import secrets
import subprocess
import time
from urllib.request import Request, urlopen
from pathlib import Path

base = "http://127.0.0.1:8000/api/v1"


def call(path, token=None, payload=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(
        base + path,
        headers=headers,
        data=json.dumps(payload).encode() if payload is not None else None,
    )
    with urlopen(req, timeout=120) as r:
        return json.load(r)


def main():
    email = f"academic-{secrets.token_hex(6)}@example.test"
    token = call(
        "/auth/register",
        payload=dict(
            email=email,
            password=secrets.token_hex(32),
            organization="DEMO · validation locale",
        ),
    )["access_token"]
    subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "api",
            "python",
            "-m",
            "scripts.manage_operator",
            email,
        ],
        check=True,
    )
    try:
        job = call("/mlops/retrain", token, {})
        for _ in range(180):
            job = call(f"/mlops/jobs/{job['id']}", token)
            if job["status"] in {"failed", "succeeded"}:
                break
            time.sleep(5)
        if job["status"] != "succeeded":
            raise RuntimeError(job)
        models = call("/mlops/models", token)
        choice = next(
            m
            for m in models
            if "Manufact" in m["sector"]
            and m["horizon"] == "6"
            and "Challenger" in m["aliases"]
        )
        release = call(
            "/mlops/promote",
            token,
            dict(name=choice["name"], version=choice["version"]),
        )
        prediction = call("/forecasts", token, dict(sector=choice["sector"], horizon=6))
        evidence = dict(
            job=job, model_count=len(models), release=release, forecast=prediction
        )
        Path("docs/compose-verification.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf8"
        )
        print(json.dumps(evidence, ensure_ascii=False))
    finally:
        subprocess.run(
            [
                "docker",
                "compose",
                "exec",
                "-T",
                "api",
                "python",
                "-m",
                "scripts.manage_operator",
                email,
                "--revoke",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()

