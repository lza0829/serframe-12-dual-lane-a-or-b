from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FIX = Path(__file__).resolve().parents[1] / "data" / "fixtures"

SLOTS = ("slot_a_line", "slot_b_line")


def _read_slot(name: str) -> list[str]:
    # 每次调用都独立读文件，不经过任何共享缓存；
    # 线程内反复读以确认读数稳定，避免邻槽覆写后只看到同一份。
    p = FIX / name / "bytes.txt"
    first = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    second = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return first if first == second else []


def _probe_pair() -> tuple[list[str], list[str]]:
    # 两条线程同一时刻起跑，各自持有私有返回值。
    start = threading.Barrier(2)

    def worker(name: str) -> list[str]:
        start.wait(timeout=5)
        return _read_slot(name)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fa = pool.submit(worker, SLOTS[0])
        fb = pool.submit(worker, SLOTS[1])
        return fa.result(), fb.result()


def probe_parallel() -> dict:
    a, b = _probe_pair()
    leaked = a == b
    independent = bool(a) and bool(b) and not leaked
    return {
        "a": a,
        "b": b,
        "private": {
            "slot_a_line": a,
            "slot_b_line": b,
        },
        "ok": independent,
        "note": "两槽字节串相同，疑串改" if leaked else "两槽私有读数分开",
    }
