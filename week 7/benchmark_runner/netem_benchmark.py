"""Benchmarking Protokol CoAP (CON/NON), MQTT QoS 1, & HTTP di bawah tc netem (Skenario A, B, C)."""

import argparse
import asyncio
import csv
import os
import subprocess
import time
from typing import Dict, List, Optional, Tuple

import aiocoap
import httpx
import paho.mqtt.client as mqtt

from stats_utils import summarize_measurements


SCENARIOS: Dict[str, dict] = {
    "A": {
        "label": "Skenario A (Baseline: 0ms, 0% loss)",
        "netem_args": [],
    },
    "B": {
        "label": "Skenario B (Degraded: delay 100ms +-20ms, loss 5%)",
        "netem_args": ["delay", "100ms", "20ms", "distribution", "normal", "loss", "5%"],
    },
    "C": {
        "label": "Skenario C (Severe WAN: delay 250ms +-50ms, loss 15%)",
        "netem_args": ["delay", "250ms", "50ms", "distribution", "normal", "loss", "15%"],
    },
}


def build_tc_replace_cmd(iface: str, netem_args: List[str]) -> List[str]:
    return ["tc", "qdisc", "replace", "dev", iface, "root", "netem", *netem_args]


def reset_tc(iface: str) -> None:
    """Hapus seluruh aturan tc netem pada antarmuka jaringan."""
    res = subprocess.run(
        ["tc", "qdisc", "del", "dev", iface, "root"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0:
        print(f"[TC-RESET] Aturan tc pada '{iface}' berhasil di-reset.")
    else:
        print(f"[TC-RESET] '{iface}' sudah bersih (tidak ada qdisc root aktif).")


def apply_tc_scenario(iface: str, scenario_key: str) -> None:
    cfg = SCENARIOS[scenario_key]
    if not cfg["netem_args"]:
        reset_tc(iface)
        return
    cmd = build_tc_replace_cmd(iface, cfg["netem_args"])
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(
            f"Gagal menjalankan '{' '.join(cmd)}': {res.stderr.strip()} "
            "(Pastikan container memiliki cap_add: NET_ADMIN dan iproute2 terpasang)"
        )
    print(f"[TC-NETEM] Diterapkan -> {' '.join(cmd)}")


async def bench_coap(
    host: str, port: int, samples: int, confirmable: bool, timeout_s: float = 3.0
) -> List[Tuple[int, Optional[float], bool]]:
    mtype = aiocoap.CON if confirmable else aiocoap.NON
    uri = f"coap://{host}:{port}/sensor/temp"
    ctx = await aiocoap.Context.create_client_context()
    records: List[Tuple[int, Optional[float], bool]] = []
    try:
        for seq in range(1, samples + 1):
            req = aiocoap.Message(code=aiocoap.GET, uri=uri, mtype=mtype)
            t0 = time.perf_counter()
            try:
                resp = await asyncio.wait_for(ctx.request(req).response, timeout=timeout_s)
                ok = resp.code.is_successful()
                rtt_ms = (time.perf_counter() - t0) * 1000.0 if ok else None
                records.append((seq, round(rtt_ms, 3) if rtt_ms is not None else None, ok))
            except Exception:
                records.append((seq, None, False))
            await asyncio.sleep(0.05)
    finally:
        await ctx.shutdown()
    return records


async def bench_http(
    host: str, port: int, samples: int, timeout_s: float = 4.0
) -> List[Tuple[int, Optional[float], bool]]:
    url = f"http://{host}:{port}/telemetry"
    records: List[Tuple[int, Optional[float], bool]] = []
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        for seq in range(1, samples + 1):
            t0 = time.perf_counter()
            try:
                resp = await client.post(
                    url, json={"node_id": "BENCH_01", "seq": seq, "temp_c": 28.5}
                )
                ok = resp.status_code in (200, 201)
                rtt_ms = (time.perf_counter() - t0) * 1000.0 if ok else None
                records.append((seq, round(rtt_ms, 3) if rtt_ms is not None else None, ok))
            except Exception:
                records.append((seq, None, False))
            await asyncio.sleep(0.05)
    return records


def bench_mqtt_qos1(
    host: str, port: int, samples: int, timeout_s: float = 4.0
) -> List[Tuple[int, Optional[float], bool]]:
    if hasattr(mqtt, "CallbackAPIVersion"):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="lab5_bench_mqtt")
    else:
        client = mqtt.Client(client_id="lab5_bench_mqtt")

    records: List[Tuple[int, Optional[float], bool]] = []
    try:
        client.connect(host, port, keepalive=30)
        client.loop_start()
        for seq in range(1, samples + 1):
            t0 = time.perf_counter()
            try:
                info = client.publish("lab5/bench/telemetry", payload=f'{{"seq":{seq}}}', qos=1)
                info.wait_for_publish(timeout=timeout_s)
                ok = info.is_published()
                rtt_ms = (time.perf_counter() - t0) * 1000.0 if ok else None
                records.append((seq, round(rtt_ms, 3) if rtt_ms is not None else None, ok))
            except Exception:
                records.append((seq, None, False))
            time.sleep(0.05)
    finally:
        client.loop_stop()
        try:
            client.disconnect()
        except Exception:
            pass
    return records


async def run_all_scenarios(args: argparse.Namespace) -> None:
    os.makedirs(args.out_dir, exist_ok=True)
    raw_csv = os.path.join(args.out_dir, "benchmark_raw.csv")
    summary_csv = os.path.join(args.out_dir, "benchmark_summary.csv")

    raw_rows = []
    summary_rows = []

    try:
        for sc in args.scenarios:
            print(f"\n=== Menjalankan {SCENARIOS[sc]['label']} ===")
            apply_tc_scenario(args.iface, sc)
            await asyncio.sleep(0.5)

            protocol_runs = [
                ("CoAP_CON", await bench_coap(args.coap_host, args.coap_port, args.samples, True)),
                ("CoAP_NON", await bench_coap(args.coap_host, args.coap_port, args.samples, False)),
                ("MQTT_QoS1", bench_mqtt_qos1(args.mqtt_host, args.mqtt_port, args.samples)),
                ("HTTP_POST", await bench_http(args.http_host, args.http_port, args.samples)),
            ]

            for proto_name, samples_out in protocol_runs:
                for seq, rtt_ms, ok in samples_out:
                    raw_rows.append(
                        {
                            "scenario": sc,
                            "protocol": proto_name,
                            "seq": seq,
                            "rtt_ms": rtt_ms if rtt_ms is not None else "",
                            "delivered": int(ok),
                        }
                    )
                stats = summarize_measurements([r[1] for r in samples_out], args.samples)
                summary_rows.append({"scenario": sc, "protocol": proto_name, **stats})
                print(
                    f"  [{proto_name:9s}] Delivery={stats['delivery_ratio_pct']:6.2f}% "
                    f"| P50={stats['p50_rtt_ms']:7.2f} ms "
                    f"| P95={stats['p95_rtt_ms']:7.2f} ms"
                )
    finally:
        reset_tc(args.iface)

    with open(raw_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["scenario", "protocol", "seq", "rtt_ms", "delivered"])
        writer.writeheader()
        writer.writerows(raw_rows)

    with open(summary_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "scenario",
                "protocol",
                "sent",
                "delivered",
                "delivery_ratio_pct",
                "p50_rtt_ms",
                "p95_rtt_ms",
                "mean_rtt_ms",
            ],
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    print(f"\n[SAVED] Raw CSV    : {raw_csv}")
    print(f"[SAVED] Summary CSV: {summary_csv}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmarking Protokol IoT dengan tc netem")
    parser.add_argument("--iface", default=os.getenv("NETEM_IFACE", "eth0"))
    parser.add_argument("--coap-host", default=os.getenv("COAP_HOST", "coap-server"))
    parser.add_argument("--coap-port", type=int, default=int(os.getenv("COAP_PORT", "5683")))
    parser.add_argument("--http-host", default=os.getenv("HTTP_HOST", "http-server"))
    parser.add_argument("--http-port", type=int, default=int(os.getenv("HTTP_PORT", "8000")))
    parser.add_argument("--mqtt-host", default=os.getenv("MQTT_HOST", "mqtt-broker"))
    parser.add_argument("--mqtt-port", type=int, default=int(os.getenv("MQTT_PORT", "1883")))
    parser.add_argument("--samples", type=int, default=25)
    parser.add_argument("--scenarios", nargs="+", choices=["A", "B", "C"], default=["A", "B", "C"])
    parser.add_argument("--out-dir", default="/app/results")
    parser.add_argument("--reset-tc", action="store_true", help="Hanya reset tc qdisc lalu keluar.")
    return parser.parse_args()


if __name__ == "__main__":
    cli_args = parse_args()
    if cli_args.reset_tc:
        reset_tc(cli_args.iface)
    else:
        asyncio.run(run_all_scenarios(cli_args))
