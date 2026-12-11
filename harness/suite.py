from __future__ import annotations

import subprocess
from pathlib import Path

from harness import dual_books, dual_slot, frame_table, synth_parse, wave_parse

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "runs"


def _run(script: str) -> tuple[bool, str]:
    path = ROOT / "scripts" / script
    RUNS.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["sh", str(path)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=180,
    )
    text = ((proc.stdout or "") + chr(10) + (proc.stderr or "")).strip()
    return proc.returncode == 0, text


def catalog_view() -> dict:
    names = (ROOT / "data" / "fixtures" / "scenario_names.txt").read_text(
        encoding="utf-8"
    ).splitlines()
    dual = dual_books.run_dual()
    dual_mount = dual["dual_mounted"]
    hooks_ok = dual["hooks_ready"]
    if dual_mount:
        if hooks_ok:
            identity = dual_books.identity_for_side()
            lines = [
                f"采纳线身份：{identity}。",
                dual_books.lock_wording(),
                "四套双线样本：另一组字节、两册对调位置、连续两拍差额、单线对照。",
            ]
        else:
            identity = ""
            lines = [
                "采纳线身份：尚未写出（双线旁路钩或合装旁路钩仍直通）。",
                "线册首页不认身份时，通关并卷不得亮绿。",
            ]
    else:
        identity = dual.get("adopted_identity", "")
        lines = [
            f"当前只挂单线成帧册：{identity}。",
            "单线通关灯色与收字按既有单线规则执行，不受锁定侧改口。",
        ]
    lines.append("本册主骨是异步成帧，不是队列满空，也不是行场像素窗。")
    lines.append("夹具只作现象样本；通关要仿真、综合晾单与页面对拍同时站住。")
    return {
        "title": "线册首页",
        "summary": f"已装夹具 {len(names)} 套，覆盖回路、奇偶、节拍、断流、邻线与合装",
        "lines": lines,
        "table": {
            "headers": ["序号", "夹具"],
            "rows": [[str(i), n] for i, n in enumerate(names, 1)],
        },
        "ok": bool(dual.get("ok")),
        "adopted_identity": identity,
        "lock": dual.get("lock"),
    }


def run_tx_wave() -> dict:
    ok, log = _run("run_sim.sh")
    lines = [ln for ln in log.splitlines() if ln.strip()][-12:]
    return {
        "title": "发沿线拍",
        "summary": "发送沿与回路字节已对齐" if ok else "发沿线拍未过",
        "lines": lines or ["（无输出）"],
        "table": {
            "headers": ["项", "结果"],
            "rows": [["回路激励", "通过" if ok else "失败"], ["标记", wave_parse.sim_banner()]],
        },
        "ok": ok,
    }


def rx_view() -> dict:
    dual = dual_books.run_dual()
    if dual["dual_mounted"]:
        adopted = dual["adopted_identity"]
        rows = []
        ok = True
        for e in dual_books._run_of(dual_books.load_samples(), dual_books.lock_side()):
            if e["mode"] == "single":
                # 单线对照只核既有单线规则，不受锁定侧改口
                label = "对照（不随锁定侧）" if e["ok"] else "对照未过"
            else:
                label = "对齐" if e["ok"] else "偏移"
            rows.append([" ".join(e["rx"]) or "—", e["identity"], label])
            ok = ok and e["ok"]
        return {
            "title": "收字成列",
            "summary": (
                f"收字成列跟随{adopted}，锁定侧决定字节列"
                if ok
                else f"收字成列跟随{adopted}，锁定侧字节列未对齐"
            ),
            "lines": [
                f"采纳线身份：{adopted}。",
                "成列只展示可读字节与过否，不甩原始结构包。",
            ],
            "table": {"headers": ["字节列", "采纳线", "对齐"], "rows": rows},
            "ok": ok,
            "adopted_identity": adopted,
        }
    rows = frame_table.byte_rows()
    ok = (RUNS / "sim.log").exists() and "TB_PASS" in (RUNS / "sim.log").read_text(
        encoding="utf-8", errors="replace"
    )
    return {
        "title": "收字成列",
        "summary": "接收字节列与期望对齐" if ok else "请先跑发沿线拍",
        "lines": ["成列只展示可读字节与过否，不甩原始结构包。"],
        "table": {"headers": ["字节", "期望"], "rows": rows},
        "ok": ok,
    }


def edges_view() -> dict:
    return {
        "title": "起止格位",
        "summary": "起位拉低、止位拉高是成帧边界",
        "lines": [
            "起位必须能在线上看到一段低电平。",
            "止位回到高电平；毛刺命运由听边策略决定，题面不点名空桩。",
        ],
        "table": {
            "headers": ["格位", "对外观感"],
            "rows": [["起位", "拉低开帧"], ["数据位", "低位先出"], ["止位", "拉高收束"]],
        },
        "ok": True,
    }


def parity_view() -> dict:
    dual = dual_books.run_dual()
    if dual["dual_mounted"]:
        adopted = dual["adopted_identity"]
        rows = []
        ok = True
        for e in dual_books._run_of(dual_books.load_samples(), dual_books.lock_side()):
            if e["mode"] == "single":
                label = "对照" if e["ok"] else "对照未过"
            else:
                label = "过" if e["ok"] else "灭"
            rows.append([e["title"], " ".join(e["rx"]) or "—", label])
            ok = ok and e["ok"]
        return {
            "title": "奇偶裁定",
            "summary": f"奇偶裁定跟随{adopted}" if ok else f"奇偶裁定跟随{adopted}，未全过",
            "lines": [f"采纳线身份：{adopted}。", dual_books.lock_wording()],
            "table": {"headers": ["样本", "字节", "奇偶"], "rows": rows},
            "ok": ok,
            "adopted_identity": adopted,
        }
    ok, log = _run("run_parity.sh")
    return {
        "title": "奇偶裁定",
        "summary": "奇偶夹具已跑通" if ok else "奇偶裁定未过",
        "lines": [ln for ln in log.splitlines() if ln.strip()][-10:] or ["（无输出）"],
        "table": {
            "headers": ["用例", "数据", "期望"],
            "rows": frame_table.parity_rows(),
        },
        "ok": ok,
    }


def baud_view() -> dict:
    ok, log = _run("run_baud.sh")
    return {
        "title": "节拍疏密",
        "summary": "节拍发生器吐沿正常" if ok else "节拍疏密未过",
        "lines": [ln for ln in log.splitlines() if ln.strip()][-8:] or ["（无输出）"],
        "ok": ok,
    }


def break_view() -> dict:
    ok, log = _run("run_break.sh")
    return {
        "title": "断流标记",
        "summary": "长拉低可记一记断流" if ok else "断流标记未过",
        "lines": [ln for ln in log.splitlines() if ln.strip()][-8:] or ["（无输出）"],
        "ok": ok,
    }


def loop_view() -> dict:
    return {
        "title": "回路对读",
        "summary": wave_parse.sim_banner(),
        "lines": [
            "发送线折回接收后，字节列必须对得上。",
            "对拍与发沿线拍、收字成列同边，缺一未完成。",
        ],
        "table": {"headers": ["序号", "夹具", "状态"], "rows": wave_parse.scenario_rows()},
        "ok": "已绿" in wave_parse.sim_banner(),
    }


def neighbor_view() -> dict:
    ok_n, log = _run("run_neighbor.sh")
    probe = dual_slot.probe_parallel()
    primary = dual_books.primary_sample()
    lamps = dual_books.per_slot_lamps(primary)
    lamp_a = lamps.get("slot_a", {"line": "", "ok": False})
    lamp_b = lamps.get("slot_b", {"line": "", "ok": False})
    # 左右两侧状态灯各自独立：扰动一侧不得带灭另一侧
    lamps_independent = dual_books.lamps_isolated(primary)
    ok = ok_n and probe["ok"] and lamps_independent
    return {
        "title": "邻线禁串",
        "summary": probe["note"] if ok else "邻线禁串未过",
        "lines": [
            f"甲槽：{' '.join(probe['a'])}",
            f"乙槽：{' '.join(probe['b'])}",
            f"左灯（{lamp_a['line'] or '空'}线）：{'亮' if lamp_a['ok'] else '灭'}；"
            f"右灯（{lamp_b['line'] or '空'}线）：{'亮' if lamp_b['ok'] else '灭'}。",
            *[ln for ln in log.splitlines() if ln.strip()][-6:],
        ],
        "table": {
            "headers": ["项", "结果"],
            "rows": [
                ["双线旁路激励", "通过" if ok_n else "失败"],
                ["双线程私有读", "分开" if probe["ok"] else "串改"],
                ["左右状态灯", "不互相串灭" if lamps_independent else "互相串灭"],
            ],
        },
        "ok": ok,
    }


def run_synth() -> dict:
    ok, log = _run("run_synth.sh")
    status = synth_parse.synth_status()
    latch_hit = synth_parse.latch_hit(log) if log else status["latch_hit"]
    ok = ok and (not latch_hit) and ("SYNTH_PASS" in log)
    return {
        "title": "综合晾单",
        "summary": "未发现锁存器痕迹" if ok else "综合晾单未过",
        "lines": [ln for ln in log.splitlines() if ln.strip()][-10:] or status["lines"],
        "table": {
            "headers": ["项", "结果"],
            "rows": [
                ["综合脚本", "通过" if ok else "失败"],
                ["锁存器痕迹", "有" if latch_hit else "无"],
            ],
        },
        "ok": ok,
    }


def dual_wave_view() -> dict:
    ok, log = _run("run_dual_books.sh")
    dual = dual_books.run_dual()
    hooks_ok = dual["hooks_ready"]
    ok = ok and hooks_ok and dual["ok"]
    return {
        "title": "双线对读",
        "summary": (
            f"锁定{dual_books.lock_label()}，{dual['adopted_identity']}，"
            f"四套样本已复现"
            if ok
            else "双线对读未过"
        ),
        "lines": dual["lines"]
        + [f"双线波形仿真门：{'干净' if ok else '未过'}",
           f"旁路钩采纳线身份：{'已写出' if hooks_ok else '仍直通'}"],
        "table": dual["table"],
        "ok": ok,
        "adopted_identity": dual["adopted_identity"],
        "lock": dual["lock"],
        "dual_mounted": dual["dual_mounted"],
    }


def run_suite() -> dict:
    a = run_tx_wave()
    b = run_synth()
    c = neighbor_view()
    d = dual_wave_view()
    cat = catalog_view()
    rx = rx_view()
    par = parity_view()

    dual_mount = bool(d.get("dual_mounted"))
    id_cat = cat.get("adopted_identity") or ""
    id_dual = d.get("adopted_identity") or ""
    id_rx = rx.get("adopted_identity") or ""
    id_par = par.get("adopted_identity") or ""
    adopted_ok = bool(d.get("adopted_ok", d.get("ok")))
    # 页面口径：首页、双线对读、收字、奇偶标明的采纳线身份必须同一
    page_ids = {x for x in (id_cat, id_dual, id_rx, id_par) if x}
    page_consistent = (not dual_mount) or (
        bool(id_cat) and len(page_ids) == 1 and id_cat == id_dual
    )
    # 收字成列、奇偶与通关并卷的通过状态紧跟同一锁定侧
    same_side = (not dual_mount) or (
        bool(rx.get("ok")) == adopted_ok
        and bool(par.get("ok")) == adopted_ok
        and id_rx == id_dual
        and id_par == id_dual
    )
    # 首页与并卷结论冲突即判失败
    conflict = dual_mount and (not page_consistent or not same_side)

    # 首页与并卷结论冲突即整笔判败
    ok = bool(a.get("ok") and b.get("ok") and c.get("ok") and d.get("ok"))
    ok = ok and page_consistent and same_side and not conflict
    return {
        "title": "通关并卷",
        "summary": (
            f"双线波形仿真门、综合晾单门同时站住；口径跟随{id_dual}"
            if ok
            else "通关并卷未齐"
        ),
        "lines": [
            f"发沿线拍：{'过' if a.get('ok') else '未过'}",
            f"综合晾单：{'过' if b.get('ok') else '未过'}",
            f"邻线禁串：{'过' if c.get('ok') else '未过'}",
            f"双线对读：{'过' if d.get('ok') else '未过'}",
            f"页面口径一致：{'是' if page_consistent else '否'}，"
            f"收字与通关同边：{'是' if same_side else '否'}。",
            f"采纳线身份：{id_dual or '未写出'}。",
            "缺任一页或口径冲突则整笔未完成。",
        ],
        "table": {
            "headers": ["合取项", "结果"],
            "rows": [
                ["发沿线拍", "过" if a.get("ok") else "未过"],
                ["综合晾单", "过" if b.get("ok") else "未过"],
                ["邻线禁串", "过" if c.get("ok") else "未过"],
                ["双线对读", "过" if d.get("ok") else "未过"],
                ["页面口径一致", "是" if page_consistent else "否"],
                ["收字与通关同边", "是" if same_side else "否"],
            ],
        },
        "ok": ok,
        "adopted_identity": id_dual,
        "lock": d.get("lock"),
    }


def guide_view() -> dict:
    return {
        "title": "入门说明",
        "summary": "串帧观测面使用约定",
        "lines": [
            "页面只展示中文摘要、表格与短备忘，不会弹出原始结构包。",
            "先看线册首页，再按需跑发沿线拍、奇偶裁定、节拍疏密、断流标记。",
            "通关并卷要求多页同时过关；综合晾单必须无锁存痕迹。",
            "菜单不用英文缩写或实验室速记词。",
        ],
        "ok": True,
    }
