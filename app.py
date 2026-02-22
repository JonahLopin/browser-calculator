from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os

app = Flask(__name__, static_folder=".")
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), "history.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expression TEXT NOT NULL,
                result TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


init_db()


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/history", methods=["GET"])
def get_history():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, expression, result, created_at FROM history ORDER BY id DESC LIMIT 100"
        ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/calculate", methods=["POST"])
def calculate():
    data = request.get_json()
    expression = data.get("expression", "").strip()
    if not expression:
        return jsonify({"error": "Empty expression"}), 400

    try:
        # Safe evaluation: only allow numeric expressions
        allowed = set("0123456789+-*/.() \t")
        if not all(c in allowed for c in expression):
            return jsonify({"error": "Invalid characters in expression"}), 400
        result = str(eval(expression, {"__builtins__": {}}, {}))
    except ZeroDivisionError:
        result = "Error: Division by zero"
    except Exception:
        result = "Error"

    with get_db() as conn:
        conn.execute(
            "INSERT INTO history (expression, result) VALUES (?, ?)",
            (expression, result),
        )
        conn.commit()

    return jsonify({"expression": expression, "result": result})


@app.route("/history", methods=["DELETE"])
def clear_history():
    with get_db() as conn:
        conn.execute("DELETE FROM history")
        conn.commit()
    return jsonify({"status": "cleared"})


@app.route("/history/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    with get_db() as conn:
        conn.execute("DELETE FROM history WHERE id = ?", (entry_id,))
        conn.commit()
    return jsonify({"status": "deleted"})


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5001))
    app.run(debug=True, port=port)
