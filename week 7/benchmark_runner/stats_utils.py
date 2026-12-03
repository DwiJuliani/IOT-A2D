"""Fungsi pembantu statistik P50/P95 RTT, Delivery Ratio (C3), dan parser CoRE Link Format."""

import math
from typing import Iterable, List


def percentile(sorted_values: List[float], pct: float) -> float:
    """Hitung persentil linear (P50/P95) pada daftar nilai terurut."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return round(sorted_values[0], 3)

    rank = (pct / 100.0) * (len(sorted_values) - 1)
    low = int(math.floor(rank))
    high = int(math.ceil(rank))
    if low == high:
        return round(sorted_values[low], 3)
    frac = rank - low
    val = sorted_values[low] + frac * (sorted_values[high] - sorted_values[low])
    return round(val, 3)


def summarize_measurements(rtts_ms: Iterable[float], total_sent: int) -> dict:
    """Hitung P50, P95, rata-rata RTT, dan Delivery Ratio (%) dari sampel."""
    valid = sorted(float(x) for x in rtts_ms if x is not None)
    delivered = len(valid)
    delivery_ratio = round((delivered / total_sent) * 100.0, 2) if total_sent > 0 else 0.0
    mean_rtt = round(sum(valid) / delivered, 3) if delivered > 0 else 0.0

    return {
        "sent": total_sent,
        "delivered": delivered,
        "delivery_ratio_pct": delivery_ratio,
        "p50_rtt_ms": percentile(valid, 50.0),
        "p95_rtt_ms": percentile(valid, 95.0),
        "mean_rtt_ms": mean_rtt,
    }


def parse_core_link_paths(link_header: str) -> List[str]:
    """Ekstrak daftar path resource dari respons RFC 6690 /.well-known/core."""
    paths: List[str] = []
    for entry in link_header.split(","):
        part = entry.strip()
        if part.startswith("<") and ">" in part:
            paths.append(part[1 : part.index(">")])
    return paths
