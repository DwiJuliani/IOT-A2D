"""Pengujian unit modul Offline Store-and-Forward SQLite (Pertanyaan C6)."""

import os
import tempfile
import unittest

from offline_store_forward import (
    count_pending_telemetry,
    enqueue_pending_telemetry,
    flush_pending_telemetry,
    init_store_db,
)


class TestOfflineStoreAndForward(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.conn = init_store_db(self.tmp.name)

    def tearDown(self):
        self.conn.close()
        for suffix in ("", "-wal", "-shm"):
            path = self.tmp.name + suffix
            if os.path.exists(path):
                os.remove(path)

    def test_fifo_enqueue_and_partial_flush(self):
        p1 = b"\x08\x01packet1"
        p2 = b"\x08\x02packet2"
        p3 = b"\x08\x03packet3"

        enqueue_pending_telemetry(self.conn, p1)
        enqueue_pending_telemetry(self.conn, p2)
        enqueue_pending_telemetry(self.conn, p3)
        self.assertEqual(count_pending_telemetry(self.conn), 3)

        # Simulasi broker pulih sebentar (hanya 2 paket sukses, paket ke-3 gagal)
        sent = []

        def flaky_publish(payload: bytes) -> bool:
            if len(sent) >= 2:
                return False
            sent.append(payload)
            return True

        flushed = flush_pending_telemetry(self.conn, flaky_publish)
        self.assertEqual(flushed, 2)
        self.assertEqual(sent, [p1, p2])
        self.assertEqual(count_pending_telemetry(self.conn), 1)

        # Broker pulih penuh: paket ke-3 harus terkirim & antrean menjadi 0
        sent_remaining = []
        flushed_rest = flush_pending_telemetry(
            self.conn, lambda payload: (sent_remaining.append(payload) or True)
        )
        self.assertEqual(flushed_rest, 1)
        self.assertEqual(sent_remaining, [p3])
        self.assertEqual(count_pending_telemetry(self.conn), 0)


if __name__ == "__main__":
    unittest.main()
