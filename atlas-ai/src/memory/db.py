import sqlite3
import os
from datetime import datetime

DB_PATH = "data/atlas.db"



def _get_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Crée les tables si elles n'existent pas déjà."""
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)

    conn.commit()
    conn.close()


def list_conversations() -> list[str]:
    """Retourne la liste des noms de discussions existantes, les plus récentes d'abord."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM conversations ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_or_create_conversation(name: str) -> int:
    """Retourne l'id de la discussion (la crée si elle n'existe pas)."""
    conn = _get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM conversations WHERE name = ?", (name,))
    row = cursor.fetchone()

    if row:
        conv_id = row[0]
    else:
        cursor.execute(
            "INSERT INTO conversations (name, created_at) VALUES (?, ?)",
            (name, datetime.now().isoformat()),
        )
        conn.commit()
        conv_id = cursor.lastrowid

    conn.close()
    return conv_id


def save_message(conversation_id: int, role: str, content: str):
    """Enregistre un message (role = 'user' ou 'assistant') dans une discussion."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
        (conversation_id, role, content, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def load_history(conversation_id: int) -> list[dict]:
    """Charge tous les messages d'une discussion, au format attendu par le LLM."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (conversation_id,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [{"role": role, "content": content} for role, content in rows]
def delete_conversation(conversation_id: int):
    """Supprime une discussion et tous ses messages."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
    cursor.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    conn.commit()
    conn.close()
