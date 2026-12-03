# CEKLIS VERIFIKASI LABORATORIUM — PRAKTIKUM MINGGU 6 (LAB-4)

**Mata Kuliah** : Teknologi Internet of Things (IoT)  
**Modul**       : Panduan Praktikum Minggu 6 — Lab-4: Mosquitto Broker, ESP32 Pub/Sub, QoS & LWT  
**Program Studi**: S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Bobot Nilai** : 2% Nilai Akhir (NA)  

---

## 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-4 (Bobot 2% NA)

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Broker Mosquitto Docker aktif dan mahasiswa berhasil membuktikan pencocokan wildcard `+` dan `#` pada MQTT Explorer/CLI. | ☐ Lulus | ____________ |
| **2** | Log transaksi QoS `0/1/2` dan pembuktian *Persistent Session* terekam lengkap sesuai Tabel 3.1–3.2. | ☐ Lulus | ____________ |
| **3** | Eksperimen `--crash-after` berhasil memicu LWT `offline` berstatus `RETAINED` tepat setelah $\approx 1,5 \times T_{\text{KA}}$. | ☐ Lulus | ____________ |
| **4** | Kendali LED irigasi ESP32 Wokwi dari MQTT Explorer + modifikasi C6 berfungsi dan telah di-*push* ke Git kelompok. | ☐ Lulus | ____________ |

> **Komposisi Nilai Lab-4 (Sesuai RPS Bagian 5.5):**  
> Fungsionalitas & bukti uji (**40%**) · Analisis data Tabel 3.1–3.2 & jawaban C1–C6 (**30%**) · Kualitas desain topik & kode/Git (**20%**) · Format laporan & ketepatan waktu (**10%**).

---

## 🎯 Panduan Demonstrasi ke Asisten Laboratorium

1. **Butir 1 — Broker Docker & Wildcard `+` / `#`:**
   - Jalankan `docker compose ps` pada `mosquitto_broker/` (`lab4-mosquitto-broker` berstatus `Up`).
   - Jalankan `topic_wildcard_demo.py` dan tunjukkan pada terminal & MQTT Explorer perbedaan tangkapan `unib/iot/irigasi/+/suhu` (`+` satu level) vs `unib/iot/irigasi/#` (`#` multi-level).
2. **Butir 2 — Log QoS 0/1/2 & Persistent Session (Tabel 3.1–3.2):**
   - Jalankan `qos_persistent_demo.py --mode all` sambil memantau `docker compose logs -f mosquitto`.
   - Tunjukkan paket `PUBACK` (QoS 1), `PUBREC`/`PUBREL`/`PUBCOMP` (QoS 2), serta pesan tertunda yang langsung terkirim saat subscriber `clean_session=False` terhubung kembali.
3. **Butir 3 — Eksperimen `--crash-after` & LWT `RETAINED` ($\approx 1,5 \times T_{\text{KA}}$):**
   - Jalankan `lwt_crash_simulator.py --watch` di Terminal 1 dan `lwt_crash_simulator.py --keepalive 10 --crash-after 6` di Terminal 2.
   - Tunjukkan bahwa $\approx 15\text{ detik}$ setelah pemutusan paksa soket, watcher & MQTT Explorer menerima `offline` dengan flag `retain=True`.
4. **Butir 4 — Kendali LED Irigasi ESP32 Wokwi + Modifikasi C6 + Git Push:**
   - Dari MQTT Explorer, kirim `ON` / `OFF` ke `unib/iot/irigasi/esp32_01/led/cmd` dan tunjukkan LED hijau (`GPIO 4`) pada simulasi Wokwi merespons instan.
   - Tunjukkan Modifikasi C6 (Auto-Irrigation Hysteresis + Max-Run Safety Watchdog cutoff ke `GPIO 18` + retained state sync) dan jalankan `git log --oneline`.
