from __future__ import annotations

import os
import sys

import requests


def main() -> None:
    base_url = os.getenv("DSPM_BASE_URL", "http://localhost:8000")
    token = os.getenv("DSPM_API_TOKEN")
    if not token:
        print("DSPM_API_TOKEN is required")
        sys.exit(1)

    headers = {"Authorization": f"Bearer {token}"}

    input_payload = {"text": "Email me at jane@example.com"}
    input_resp = requests.post(
        f"{base_url}/api/v1/enforce/input", json=input_payload, headers=headers, timeout=5
    )
    input_resp.raise_for_status()
    input_data = input_resp.json()
    assert input_data["decision"] in {"REDACT", "ALLOW"}

    output_payload = {"text": "Here is a secret: sk-abcdef1234567890"}
    output_resp = requests.post(
        f"{base_url}/api/v1/enforce/output", json=output_payload, headers=headers, timeout=5
    )
    output_resp.raise_for_status()
    output_data = output_resp.json()
    assert output_data["decision"] in {"BLOCK", "ALLOW"}

    print("Smoke tests passed")


if __name__ == "__main__":
    main()
