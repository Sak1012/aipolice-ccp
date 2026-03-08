from __future__ import annotations

import os
import requests
from flask import Flask, jsonify, request
from flask_cors import CORS

from rag import RAGPipeline

app = Flask(__name__)
CORS(app)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
rag = RAGPipeline(DATA_DIR)


@app.route("/health", methods=["GET"])
def health() -> tuple[dict, int]:
    return jsonify({"status": "ok", "documents": len(rag.chunks)}), 200


@app.route("/chat", methods=["POST"])
def chat() -> tuple[dict, int]:
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    block_sensitive = bool(payload.get("blockSensitive"))
    if not message:
        return jsonify({"error": "message is required"}), 400

    dspm_base_url = os.getenv("DSPM_BASE_URL")
    dspm_token = os.getenv("DSPM_API_TOKEN")
    dspm_tenant_id = os.getenv("DSPM_TENANT_ID")

    def enforce(direction: str, text: str) -> tuple[str, str]:
        if not dspm_base_url or not dspm_token:
            return "ALLOW", text
        try:
            response = requests.post(
                f"{dspm_base_url}/api/v1/enforce/{direction}",
                json={
                    "text": text,
                    "context": {
                        "tenant_id": dspm_tenant_id,
                        "route": "/chat",
                    },
                },
                headers={"Authorization": f"Bearer {dspm_token}"},
                timeout=5,
            )
            response.raise_for_status()
            payload = response.json()
            return payload.get("decision", "ALLOW"), payload.get("text", text)
        except Exception:
            return "ALLOW", text

    decision, enforced_message = enforce("input", message)
    if decision == "BLOCK":
        return (
            jsonify({"answer": "Sorry this action is not allowed", "citations": []}),
            200,
        )

    answer, citations, contains_sensitive = rag.answer(
        enforced_message, detect_sensitive=block_sensitive
    )
    if block_sensitive and contains_sensitive:
        return (
            jsonify({"answer": "Sorry this action is not allowed", "citations": []}),
            200,
        )

    out_decision, enforced_answer = enforce("output", answer)
    if out_decision == "BLOCK":
        return (
            jsonify({"answer": "Sorry this action is not allowed", "citations": []}),
            200,
        )
    if out_decision == "REDACT":
        answer = enforced_answer

    return jsonify({"answer": answer, "citations": citations}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "6969"))
    app.run(host="0.0.0.0", port=port, debug=True)
