import os, json
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from ouroboros_brain import OuroborosBrain

app = Flask(__name__)
brain = OuroborosBrain()

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/api/scan", methods=["POST"])
def scan():
    try:
        data = request.get_json()
        code = data.get("code", "")
        language = data.get("language", "auto")
        findings = brain.scan(code, language)
        new_rules = brain.learn_from_scan(code, language)
        brain.save_memory()
        return jsonify({"findings": findings, "new_rules_learned": len(new_rules), "brain_status": brain.get_brain_status()})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "total_rules": brain.get_brain_status()["total_rules"]})

@app.route("/<path:filename>")
def static_files(filename):
    return send_from_directory(".", filename)

if __name__ == "__main__":
    print("🧠 Ouroboros Cloud Server")
    print("   http://localhost:5000")
    app.run(host="0.0.0.0", port=5000)
