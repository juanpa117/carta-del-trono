import os
import re
import secrets
import sqlite3
import xml.sax.saxutils as xml_escape
from pathlib import Path

import requests
from flask import Flask, abort, jsonify, make_response, request, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)
DB_PATH = Path(os.environ.get("DATABASE_PATH", INSTANCE_DIR / "cartas.sqlite3"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, static_folder=None)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS letters (
            token TEXT PRIMARY KEY,
            recipient TEXT NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")


init_db()


@app.get("/")
def home():
    return send_from_directory(BASE_DIR / "templates", "index.html")


@app.get("/c/<token>")
def shared_letter_page(token):
    if not re.fullmatch(r"[A-Za-z0-9_-]{12,80}", token):
        abort(404)
    return send_from_directory(BASE_DIR / "templates", "index.html")


@app.post("/api/letters")
def create_letter():
    data = request.get_json(silent=True) or {}
    recipient = str(data.get("to", "")).strip()[:50]
    sender = str(data.get("from", "")).strip()[:50]
    message = str(data.get("message", "")).strip()[:900]
    if not recipient or not sender or not message:
        return jsonify(error="Faltan datos para guardar la carta."), 400

    token = secrets.token_urlsafe(24)
    with db() as con:
        con.execute(
            "INSERT INTO letters(token, recipient, sender, message) VALUES (?, ?, ?, ?)",
            (token, recipient, sender, message),
        )
    return jsonify(token=token, url=request.url_root.rstrip("/") + "/c/" + token)


@app.get("/api/letters/<token>")
def get_letter(token):
    if not re.fullmatch(r"[A-Za-z0-9_-]{12,80}", token):
        abort(404)
    with db() as con:
        row = con.execute(
            "SELECT recipient, sender, message FROM letters WHERE token = ?", (token,)
        ).fetchone()
    if row is None:
        return jsonify(error="No encontramos esta carta."), 404
    return jsonify(dict(row))


@app.post("/api/tts")
def text_to_speech():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()
    if not text or len(text) > 900:
        return jsonify(error="El texto debe tener entre 1 y 900 caracteres."), 400

    key = os.environ.get("AZURE_SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION")
    if not key or not region:
        return jsonify(error="La voz fija todavía no está configurada en el servidor."), 503

    safe_text = xml_escape.escape(text)
    ssml = f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis"
      xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="es-MX">
      <voice name="es-MX-JorgeNeural">
        <prosody rate="-12%" pitch="-10%" volume="+3dB">{safe_text}</prosody>
      </voice>
    </speak>'''
    endpoint = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    try:
        response = requests.post(
            endpoint,
            headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                "User-Agent": "ElCastilloDelGuardian",
            },
            data=ssml.encode("utf-8"),
            timeout=30,
        )
        if response.status_code != 200:
            app.logger.warning("Azure Speech respondió %s", response.status_code)
            return jsonify(error="El servicio de voz no pudo generar el audio."), 502
        result = make_response(response.content)
        result.headers["Content-Type"] = "audio/mpeg"
        result.headers["Cache-Control"] = "no-store"
        return result
    except requests.RequestException:
        return jsonify(error="No se pudo conectar con el servicio de voz."), 502


@app.get("/health")
def health():
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
