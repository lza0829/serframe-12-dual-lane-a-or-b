"""双线成帧册裁定：锁定侧、四套样本、页面口径与钩子身份核对。

锁定侧不缓存：每次调用都从环境变量或落盘文件读取，冷启动后结论一致。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "data" / "fixtures"
RUNS = ROOT / "data" / "runs"

SAMPLES = FIX / "dual_books.json"
LOCK_FILE = RUNS / "dual_lock.txt"
LOCK_ENV = "SERFRAME_DUAL_LOCK"
MOUNT_ENV = "SERFRAME_MOUNT"

LINE_FOR_SIDE = {"a": "甲", "b": "乙"}
SIDE_FOR_LINE = {"甲": "a", "乙": "b"}


def _norm_side(value: str | None) -> str:
    v = (value or "").strip().lower()
    return v if v in ("a", "b") else ""


def lock_side() -> str:
    """当前锁定侧；环境变量优先，其次落盘文件，缺省锁甲。"""
    side = _norm_side(os.environ.get(LOCK_ENV))
    if side:
        return side
    try:
        side = _norm_side(LOCK_FILE.read_text(encoding="utf-8"))
    except OSError:
        side = ""
    return side or "a"


def set_lock_side(side: str) -> str:
    side = _norm_side(side)
    if not side:
        raise ValueError("锁定侧只能是 a 或 b")
    RUNS.mkdir(parents=True, exist_ok=True)
    LOCK_FILE.write_text(side + "\n", encoding="utf-8")
    return side


def lock_label(side: str | None = None) -> str:
    side = side or lock_side()
    return "甲线" if side == "a" else "乙线"


def identity_for_side(side: str | None = None) -> str:
    return f"{lock_label(side)}成帧册"


def lock_wording(side: str | None = None) -> str:
    side = side or lock_side()
    me = identity_for_side(side)
    other = "乙线成帧册" if side == "a" else "甲线成帧册"
    return (
        f"双线成帧册并存时，收字成列、奇偶裁定与通关并卷只按{me}裁定，"
        f"{other}无权单独更改状态灯。"
    )


def _slot_dirs() -> list[Path]:
    return [FIX / "slot_a_line", FIX / "slot_b_line"]


def mounted_dual() -> bool:
    """两本槽位册都挂载才算双线；环境变量 > 落盘状态 > 夹具存在性。"""
    forced = (os.environ.get(MOUNT_ENV) or "").strip().lower()
    if forced in ("single", "单线"):
        return False
    if forced in ("dual", "双线"):
        return True
    try:
        saved = (RUNS / "dual_mount.txt").read_text(encoding="utf-8").strip().lower()
    except OSError:
        saved = ""
    if saved in ("single", "单线"):
        return False
    if saved in ("dual", "双线"):
        return True
    return all((d / "bytes.txt").exists() for d in _slot_dirs())


def set_mount(dual: bool) -> None:
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / "dual_mount.txt").write_text(
        "dual\n" if dual else "single\n", encoding="utf-8"
    )


def load_samples() -> list[dict]:
    data = json.loads(SAMPLES.read_text(encoding="utf-8"))
    return list(data.get("samples") or [])


def sample_by_id(sid: str) -> dict | None:
    for s in load_samples():
        if s.get("id") == sid:
            return s
    return None


def primary_sample() -> dict:
    for s in load_samples():
        if s.get("kind") == "dual_conflict":
            return s
    return load_samples()[0]


def _book_verdict(book: dict, sample: dict) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if int(book.get("div", -1)) != int(sample.get("wire_div", -2)):
        reasons.append("节拍疏密对不上")
    if book.get("parity") != sample.get("wire_parity"):
        reasons.append("奇偶口径对不上")
    if int(book.get("span", 1)) != int(sample.get("wire_span", 1)):
        reasons.append("连续两拍采样错位")
    if not book.get("bytes"):
        reasons.append("无私有字节")
    return (not reasons), reasons


def _pick_book(books: dict, line: str) -> dict | None:
    for book in books.values():
        if book.get("line") == line:
            return book
    return None


def per_slot_lamps(sample: dict) -> dict:
    """左右槽各自按自身册子对线上的口径点亮，互不连坐。"""
    out = {}
    for slot in ("slot_a", "slot_b"):
        book = sample.get("books", {}).get(slot)
        if book:
            ok, _ = _book_verdict(book, sample)
            out[slot] = {"line": book.get("line", ""), "ok": bool(ok)}
    return out


def lamps_isolated(sample: dict | None = None) -> bool:
    """扰动一侧册子的节拍，另一侧状态灯不得跟着变。"""
    sample = sample or primary_sample()
    books = sample.get("books") or {}
    if len(books) < 2:
        return False
    base = per_slot_lamps(sample)
    if set(base) != {"slot_a", "slot_b"}:
        return False
    for victim in ("slot_a", "slot_b"):
        other = "slot_b" if victim == "slot_a" else "slot_a"
        perturbed = json.loads(json.dumps(sample))
        perturbed["books"][victim]["div"] = int(perturbed["books"][victim]["div"]) + 1
        after = per_slot_lamps(perturbed)
        if after[other] != base[other]:
            return False
    # 两侧裁定必须来自各自册子，不能共用同一结果
    da, _ = _book_verdict(books["slot_a"], sample)
    db_, _ = _book_verdict(books["slot_b"], sample)
    return base["slot_a"]["ok"] == da and base["slot_b"]["ok"] == db_


def evaluate_sample(sample: dict, side: str | None = None) -> dict:
    side = _norm_side(side) or lock_side()
    books = sample.get("books") or {}
    dual = len(books) > 1
    if dual:
        line = LINE_FOR_SIDE[side]
        adopted = _pick_book(books, line)
        identity = f"{line}线成帧册"
    else:
        adopted = next(iter(books.values()))
        identity = f"{adopted.get('line', '')}线成帧册"
        side = SIDE_FOR_LINE.get(adopted.get("line", ""), side)
    if adopted is None:
        return {
            "id": sample.get("id"),
            "title": sample.get("title"),
            "kind": sample.get("kind"),
            "mode": "dual" if dual else "single",
            "identity": identity,
            "lock": side if dual else None,
            "rx": [],
            "ok": False,
            "reasons": ["锁定侧册子未挂载"],
            "lamps": per_slot_lamps(sample),
        }
    ok, reasons = _book_verdict(adopted, sample)
    return {
        "id": sample.get("id"),
        "title": sample.get("title"),
        "kind": sample.get("kind"),
        "mode": "dual" if dual else "single",
        "identity": identity,
        "lock": side if dual else None,
        "rx": list(adopted.get("bytes") or []),
        "ok": ok,
        "reasons": reasons,
        "lamps": per_slot_lamps(sample),
    }


def inversion_audit() -> dict:
    """两份双线冲突样本：锁甲与锁乙的通过状态、收字必须整套互换。"""
    rows = []
    ok = True
    for s in load_samples():
        if s.get("kind") != "dual_conflict":
            continue
        a = evaluate_sample(s, "a")
        b = evaluate_sample(s, "b")
        inverted = bool(a["ok"]) != bool(b["ok"])
        rx_swapped = a["rx"] != b["rx"]
        lamps_same = a["lamps"] == b["lamps"]
        good = inverted and rx_swapped and lamps_same
        ok = ok and good
        rows.append(
            {
                "id": s.get("id"),
                "a_ok": bool(a["ok"]),
                "b_ok": bool(b["ok"]),
                "a_rx": a["rx"],
                "b_rx": b["rx"],
                "inverted": inverted,
                "rx_swapped": rx_swapped,
                "lamps_stable": lamps_same,
                "ok": good,
            }
        )
    return {"ok": ok and len(rows) >= 2, "rows": rows}


def hooks_ready() -> bool:
    """双线旁路钩与合装旁路钩必须真正驱动采纳线身份，不能只声明端口后硬直通。"""
    try:
        dual = (ROOT / "rtl" / "dual_lane.v").read_text(encoding="utf-8")
        batch = (ROOT / "rtl" / "batch_lane.v").read_text(encoding="utf-8")
    except OSError:
        return False
    dual_drives = "assign adopted_line" in dual and "lock_b" in dual
    batch_drives = "adopted_line <=" in batch and "line_sel" in batch
    # 两路数据仍须各自直通，邻线禁串的前提不能丢
    passthrough = "assign a_out = a_in" in dual and "assign b_out = b_in" in dual
    return dual_drives and batch_drives and passthrough


def _run_of(samples: list[dict], side: str) -> list[dict]:
    return [evaluate_sample(s, side) for s in samples]


def run_dual(side: str | None = None) -> dict:
    side = _norm_side(side) or lock_side()
    samples = load_samples()
    single = [s for s in samples if s.get("kind") == "single"]
    dual_mount = mounted_dual()
    active = samples if dual_mount else single
    evals = _run_of(active, side)
    audit = inversion_audit()

    identity = identity_for_side(side) if dual_mount else (
        evals[0]["identity"] if evals else identity_for_side(side)
    )

    single_stable = True
    for s in single:
        a = evaluate_sample(s, "a")
        b = evaluate_sample(s, "b")
        single_stable = single_stable and a["ok"] and b["ok"] and a["rx"] == b["rx"]

    conflict_n = sum(1 for s in samples if s.get("kind") == "dual_conflict")
    complete = len(single) >= 1 and conflict_n >= 2
    adopted_all_ok = bool(evals) and all(e["ok"] for e in evals)
    if dual_mount:
        ok = bool(audit["ok"] and single_stable and complete and hooks_ready())
    else:
        ok = adopted_all_ok
    # 通关并卷的通过状态紧跟采纳侧：采纳册判灭，本页不得亮绿
    ok = ok and adopted_all_ok

    lines = [
        f"采纳线身份：{identity}。",
        lock_wording(side) if dual_mount else "当前只挂单线成帧册，按既有单线规则裁定，锁定侧不改口。",
        "四套样本：另一组字节、两册对调位置、连续两拍差额、单线对照。",
    ]
    if dual_mount:
        for row in audit["rows"]:
            lines.append(
                f"{row['id']}：锁甲{'过' if row['a_ok'] else '灭'} / "
                f"锁乙{'过' if row['b_ok'] else '灭'}，"
                f"{'已互换' if row['ok'] else '未整套互换'}。"
            )
    else:
        lines.append("只挂单线：锁定侧拨到任一边，收字与灯色都不变。")

    table_rows = []
    for e in evals:
        table_rows.append(
            [
                e["title"],
                e["mode"] == "dual" and "双线" or "单线",
                e["identity"],
                " ".join(e["rx"]) or "—",
                "过" if e["ok"] else "灭",
            ]
        )
    if dual_mount:
        for slot, lamp in per_slot_lamps(primary_sample()).items():
            table_rows.append(
                [
                    f"邻槽状态灯（{'左' if slot == 'slot_a' else '右'}）",
                    lamp["line"] or "空",
                    f"{lamp['line'] or '空'}线成帧册",
                    "—",
                    "亮" if lamp["ok"] else "灭",
                ]
            )

    return {
        "title": "双线对读",
        "summary": (
            f"锁定{lock_label(side)}：收字、奇偶与通关并卷跟随{identity}"
            if dual_mount
            else "仅挂单线成帧册，按既有单线规则"
        ),
        "lines": lines,
        "table": {
            "headers": ["样本", "挂载", "采纳线", "收字", "状态"],
            "rows": table_rows,
        },
        "ok": ok,
        "adopted_identity": identity,
        "adopted_ok": adopted_all_ok,
        "lock": side if dual_mount else None,
        "dual_mounted": dual_mount,
        "audit": audit,
        "hooks_ready": hooks_ready(),
    }
