"""Modul C6: Offline Store-and-Forward berbasis SQLite untuk Edge Gateway."""

from datetime import datetime, timezone
import sqlite3
from typing import Callable


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS pending_telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payload_proto BLOB NOT NULL,
    created_at TEXT NOT NULL
);
"""


def init_store_db(db_path: str) -> sqlite3.Connection:
    """Inisialisasi koneksi SQLite dan tabel pending_telemetry."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute(CREATE_TABLE_SQL)
    conn.commit()
    return conn


def enqueue_pending_telemetry(conn: sqlite3.Connection, payload_proto: bytes) -> int:
    """Simpan payload biner Protobuf ke antrean offline SQLite saat broker terputus."""
    created_at = datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        "INSERT INTO pending_telemetry (payload_proto, created_at) VALUES (?, ?)",
        (sqlite3.Binary(payload_proto), created_at),
    )
    conn.commit()
    return int(cursor.lastrowid)


def count_pending_telemetry(conn: sqlite3.Connection) -> int:
    """Hitung jumlah payload Protobuf yang masih menunggu pengiriman ulang."""
    row = conn.execute("SELECT COUNT(*) FROM pending_telemetry").fetchone()
    return int(row[0]) if row else 0


def flush_pending_telemetry(
    conn: sqlite3.Connection,
    publish_fn: Callable[[bytes], bool],
    batch_limit: int = 100,
) -> int:
    """Kirim ulang payload tertunda secara FIFO dan hapus hanya jika sukses terkirim.

    Args:
        conn: Koneksi SQLite aktif.
        publish_fn: Fungsi pengirim payload bytes yang mengembalikan True jika sukses.
        batch_limit: Batas maksimum rekaman per siklus flush agar loop utama tetap responsif.

    Returns:
        Jumlah rekaman yang berhasil dikirim dan dihapus dari buffer.
    """
    rows = conn.execute(
        "SELECT id, payload_proto FROM pending_telemetry ORDER BY id ASC LIMIT ?",
        (batch_limit,),
    ).fetchall()

    flushed_count = 0
    for row_id, payload_blob in rows:
        payload_bytes = bytes(payload_blob)
        if not publish_fn(payload_bytes):
            # Pertahankan urutan FIFO: hentikan flush saat broker kembali gagal menerima.
            break
        conn.execute("DELETE FROM pending_telemetry WHERE id = ?", (row_id,))
        conn.commit()
        flushed_count += 1

    return flushed_count
