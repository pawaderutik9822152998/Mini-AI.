
import os
import sqlite3
import time
from pathlib import Path
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    flash
)

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from google import genai


# ==========================================
# 1. APP CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY") or "development-secret-change-this"

DATABASE = BASE_DIR / "database" / "miniai.db"

DATABASE.parent.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. DATABASE CONNECTION
# ==========================================

def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


# ==========================================
# 3. DATABASE INITIALIZATION
# ==========================================

def init_db():

    with get_db() as db:

        # Users table
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                password TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Existing database migration
        columns = [
            column["name"]
            for column in db.execute("PRAGMA table_info(users)").fetchall()
        ]

        if "password_hash" not in columns:
            db.execute("""
                ALTER TABLE users
                ADD COLUMN password_hash TEXT
            """)

        if "password" not in columns:
            db.execute("""
                ALTER TABLE users
                ADD COLUMN password TEXT
            """)

        if "created_at" not in columns:
            db.execute("""
                ALTER TABLE users
                ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            """)

        # Chats table
        db.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL DEFAULT 'New chat',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # Messages table
        db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id) REFERENCES chats(id)
            )
        """)


# ==========================================
# 4. LOGIN REQUIRED DECORATOR
# ==========================================

def login_required(f):

    @wraps(f)
    def decorated_function(*args, **kwargs):

        if not session.get("user_id"):
            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function


# ==========================================
# 5. HOME
# ==========================================

@app.route("/")
def home():
    return redirect(url_for("dashboard"))


# ==========================================
# 6. REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill all fields.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("register"))

        try:

            with get_db() as db:

                cursor = db.execute("""
                    INSERT INTO users (name, email, password_hash)
                    VALUES (?, ?, ?)
                """, (
                    name,
                    email,
                    generate_password_hash(password)
                ))

                user_id = cursor.lastrowid

            session.clear()
            session["user_id"] = user_id
            session["user_name"] = name

            return redirect(url_for("dashboard"))

        except sqlite3.IntegrityError:

            flash("Email already registered.", "error")
            return redirect(url_for("register"))

    return render_template("register.html")


# ==========================================
# 7. LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as db:

            user = db.execute("""
                SELECT *
                FROM users
                WHERE email = ?
            """, (email,)).fetchone()

        if (
            user
            and user["password_hash"]
            and check_password_hash(user["password_hash"], password)
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# ==========================================
# 8. LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==========================================
# 9. FORGOT PASSWORD
# ==========================================

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        flash(
            "Email password reset is not configured yet.",
            "info"
        )

    return render_template("forgot-password.html")

# ==========================================
# 10. SUBSCRIPTION PLANS
# ==========================================

@app.route("/subscription")
def subscription():
    return render_template("subscription.html")


# ==========================================
# 10. DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",
        user_name=session.get("user_name", "User")
    )


# ==========================================
# 11. GET ALL USER CHATS
# ==========================================

@app.route("/api/chats")
@login_required
def get_chats():

    with get_db() as db:

        chats = db.execute("""
            SELECT id, title
            FROM chats
            WHERE user_id = ?
            ORDER BY id DESC
        """, (session["user_id"],)).fetchall()

    return jsonify({
        "chats": [dict(chat) for chat in chats]
    })


# ==========================================
# 12. CREATE NEW CHAT
# ==========================================

@app.route("/api/new-chat", methods=["POST"])
@login_required
def new_chat():

    with get_db() as db:

        cursor = db.execute("""
            INSERT INTO chats (user_id, title)
            VALUES (?, ?)
        """, (
            session["user_id"],
            "New chat"
        ))

        chat_id = cursor.lastrowid

    return jsonify({
        "chat_id": chat_id
    })


# ==========================================
# 13. CHAT HISTORY
# ==========================================

@app.route("/api/history/<int:chat_id>")
@login_required
def chat_history(chat_id):

    with get_db() as db:

        chat = db.execute("""
            SELECT id
            FROM chats
            WHERE id = ? AND user_id = ?
        """, (
            chat_id,
            session["user_id"]
        )).fetchone()

        if not chat:
            return jsonify({
                "error": "Chat not found."
            }), 404

        messages = db.execute("""
            SELECT role, content
            FROM messages
            WHERE chat_id = ?
            ORDER BY id
        """, (chat_id,)).fetchall()

    return jsonify({
        "messages": [dict(message) for message in messages]
    })


# ==========================================
# 14. DELETE CHAT
# ==========================================

@app.route("/api/delete-chat/<int:chat_id>", methods=["DELETE"])
@login_required
def delete_chat(chat_id):

    with get_db() as db:

        chat = db.execute("""
            SELECT id
            FROM chats
            WHERE id = ? AND user_id = ?
        """, (
            chat_id,
            session["user_id"]
        )).fetchone()

        if not chat:
            return jsonify({
                "error": "Chat not found."
            }), 404

        db.execute("""
            DELETE FROM messages
            WHERE chat_id = ?
        """, (chat_id,))

        db.execute("""
            DELETE FROM chats
            WHERE id = ? AND user_id = ?
        """, (
            chat_id,
            session["user_id"]
        ))

    return jsonify({
        "success": True
    })


# ==========================================

@app.route("/api/chat", methods=["POST"])
@login_required
def chat():

    data = request.get_json(silent=True) or {}

    message = (data.get("message") or "").strip()
    chat_id = data.get("chat_id")

    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    if len(message) > 10000:
        return jsonify({"error": "Message is too long."}), 400

    if not chat_id:
        return jsonify({"error": "Please create a chat first."}), 400

    try:
        chat_id = int(chat_id)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid chat ID."}), 400

    # Check chat ownership and get previous messages
    with get_db() as db:

        chat_record = db.execute("""
            SELECT id, title
            FROM chats
            WHERE id = ? AND user_id = ?
        """, (chat_id, session["user_id"])).fetchone()

        if not chat_record:
            return jsonify({"error": "Chat not found."}), 404

        previous_messages = db.execute("""
            SELECT role, content
            FROM messages
            WHERE chat_id = ?
            ORDER BY id
        """, (chat_id,)).fetchall()

    # Gemini API configuration
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return jsonify({
            "error": "Gemini API key is not configured."
        }), 503

    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    # Prepare previous conversation
    conversation = []

    for item in previous_messages:

        role_name = (
            "Assistant" if item["role"] == "assistant" else "User"
        )

        conversation.append(
            f"{role_name}: {item['content']}"
        )

    conversation.append(f"User: {message}")

    prompt = "\n\n".join(conversation) + "\n\nAssistant:"

    # Generate Gemini response
    try:
        client = genai.Client(api_key=api_key)

                # Automatic Retry System
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )

                ai_reply = response.text
                break

            except Exception as e:
                error_text = str(e)

                retryable = any(code in error_text for code in [
                    "429", "500", "502", "503", "504",
                    "UNAVAILABLE", "RESOURCE_EXHAUSTED"
                ])

                if not retryable or attempt == 2:
                    raise

                wait_seconds = 2 ** (attempt + 1)

                print(f"Gemini error. Retrying in {wait_seconds} seconds...")
                time.sleep(wait_seconds)

        if not ai_reply:
            return jsonify({
                "error": "Gemini returned an empty response."
            }), 502

    except Exception as e:
        print("GEMINI ERROR:", repr(e))

        app.logger.exception("Gemini API request failed")

        return jsonify({
            "error": "Gemini AI service is unavailable. Please try again."
        }), 502

    # Save messages after successful response
    with get_db() as db:

        db.execute("""
            INSERT INTO messages (chat_id, role, content)
            VALUES (?, ?, ?)
        """, (chat_id, "user", message))

        db.execute("""
            INSERT INTO messages (chat_id, role, content)
            VALUES (?, ?, ?)
        """, (chat_id, "assistant", ai_reply))

        if chat_record["title"] == "New chat":

            title = message[:40]

            db.execute("""
                UPDATE chats
                SET title = ?
                WHERE id = ? AND user_id = ?
            """, (title, chat_id, session["user_id"]))

    return jsonify({
        "chat_id": chat_id,
        "reply": ai_reply
    })


    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return jsonify({
            "error": "OpenAI API key is not configured."
        }), 503

    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    # Prepare conversation
    conversation = [
        {
            "role": item["role"],
            "content": item["content"]
        }
        for item in previous_messages
    ]

    conversation.append({
        "role": "user",
        "content": message
    })

    # OpenAI API request
    

    # OpenAI API request

    try:
        client = OpenAI(api_key=api_key)

        response = client.responses.create(
            model=model,
            input=conversation
        )

        ai_reply = response.output_text

        if not ai_reply:
            return jsonify({
                "error": "AI returned an empty response."
            }), 502

    except Exception as error:
        error_message = str(error).lower()

        app.logger.exception("OpenAI API request failed")

        if "429" in error_message or "rate limit" in error_message:
            return jsonify({
                "error": "AI usage limit reached. Please try again later."
            }), 429

        elif "401" in error_message or "authentication" in error_message:
            return jsonify({
                "error": "Invalid API credentials."
            }), 401

        elif "503" in error_message or "502" in error_message:
            return jsonify({
                "error": "AI service is temporarily unavailable."
            }), 503

        else:
            return jsonify({
                "error": "Something went wrong with the AI service."
            }), 500

    # Save messages after successful response


    # Save messages only after successful AI response
    with get_db() as db:

        db.execute("""
            INSERT INTO messages (chat_id, role, content)
            VALUES (?, ?, ?)
        """, (
            chat_id,
            "user",
            message
        ))

        db.execute("""
            INSERT INTO messages (chat_id, role, content)
            VALUES (?, ?, ?)
        """, (
            chat_id,
            "assistant",
            ai_reply
        ))

        # Update chat title from first message
        if chat_record["title"] == "New chat":

            title = message[:40]

            db.execute("""
                UPDATE chats
                SET title = ?
                WHERE id = ? AND user_id = ?
            """, (
                title,
                chat_id,
                session["user_id"]
            ))

    return jsonify({
        "chat_id": chat_id,
        "reply": ai_reply
    })


# ==========================================
# 16. RUN APPLICATION
# ==========================================

# Initialize database
init_db()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
