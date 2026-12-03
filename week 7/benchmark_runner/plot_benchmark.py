"""Generator Grafik C3: P50/P95 RTT & Delivery Ratio (%) dari Hasil CSV Benchmarking."""

import argparse
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot_summary(summary_csv: str, out_png: str) -> None:
    rows = []
    with open(summary_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    if not rows:
        raise ValueError(f"Tidak ada data di {summary_csv}")

    scenarios = sorted({r["scenario"] for r in rows})
    protocols = []
    for r in rows:
        if r["protocol"] not in protocols:
            protocols.append(r["protocol"])

    lookup = {(r["scenario"], r["protocol"]): r for r in rows}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    bar_width = 0.18
    x_positions = list(range(len(scenarios)))

    for idx, proto in enumerate(protocols):
        offsets = [x + (idx - (len(protocols) - 1) / 2.0) * bar_width for x in x_positions]
        p50_vals = [float(lookup[(sc, proto)]["p50_rtt_ms"]) for sc in scenarios]
        p95_vals = [float(lookup[(sc, proto)]["p95_rtt_ms"]) for sc in scenarios]
        deliv_vals = [float(lookup[(sc, proto)]["delivery_ratio_pct"]) for sc in scenarios]

        # Plot P95 sebagai latar lebih terang & P50 sebagai batang solid di depannya
        ax1.bar(offsets, p95_vals, width=bar_width, alpha=0.45, label=f"{proto} P95")
        ax1.bar(offsets, p50_vals, width=bar_width, alpha=0.95, label=f"{proto} P50")
        ax2.bar(offsets, deliv_vals, width=bar_width, label=proto)

    ax1.set_title("Perbandingan P50 & P95 RTT per Skenario tc netem")
    ax1.set_xlabel("Skenario Jaringan")
    ax1.set_ylabel("Round-Trip Time (ms)")
    ax1.set_xticks(x_positions)
    ax1.set_xticklabels([f"Skenario {s}" for s in scenarios])
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(fontsize=7, ncol=2)

    ax2.set_title("Delivery Ratio (%) per Protokol")
    ax2.set_xlabel("Skenario Jaringan")
    ax2.set_ylabel("Delivery Ratio (%)")
    ax2.set_ylim(0, 110)
    ax2.set_xticks(x_positions)
    ax2.set_xticklabels([f"Skenario {s}" for s in scenarios])
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8)

    fig.tight_layout()
    os.makedirs(os.path.dirname(out_png) or ".", exist_ok=True)
    fig.savefig(out_png)
    print(f"[PLOT] Grafik P50/P95 RTT & Delivery Ratio tersimpan di: {out_png}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Buat Grafik C3 P50/P95 RTT & Delivery Ratio")
    parser.add_argument("--summary-csv", default="/app/results/benchmark_summary.csv")
    parser.add_argument("--out-png", default="/app/results/grafik_p50_p95_delivery.png")
    args = parser.parse_args()
    plot_summary(args.summary_csv, args.out_png)
