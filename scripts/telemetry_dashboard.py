#!/usr/bin/env python3
"""
Zero-Token Local Context Telemetry Dashboard (multi-agent-os v1.2)
Author: Bay Syawala - BayHub.id

Usage (from any project root, 0 AI tokens):
    python tools/telemetry_dashboard.py
    python tools/telemetry_dashboard.py --serve
    python tools/telemetry_dashboard.py --all
    python tools/telemetry_dashboard.py --out docs/telemetry_dashboard.html --no-open
"""

import argparse
import html
import http.server
import json
import re
import socketserver
import urllib.parse
import webbrowser
from datetime import datetime
from pathlib import Path


def detect_project_root() -> Path:
    """Resolve project root reliably whether run from root, tools/, or directly from global skill."""
    cwd = Path.cwd().resolve()
    script_dir = Path(__file__).resolve().parent
    # Case 1: Running project-local tools/telemetry_dashboard.py from inside tools/
    if script_dir == cwd and cwd.name.lower() == "tools":
        return cwd.parent
    # Case 2: Running project-local tools/telemetry_dashboard.py from anywhere
    if script_dir.name.lower() == "tools" and script_dir.parent != Path.home():
        return script_dir.parent
    # Case 3: Running global skill script directly from inside a project's tools/ folder
    if cwd.name.lower() == "tools" and (cwd / "telemetry_dashboard.py").exists():
        return cwd.parent
    return cwd


def build_workspace_needles(project_root: Path) -> list:
    """Build normalized full-path match needles so generic folder names never match other projects."""
    p_fwd = str(project_root.resolve()).replace("\\", "/").lower()
    p_bs = p_fwd.replace("/", "\\")
    p_esc = p_fwd.replace("/", "\\\\")
    p_uri = urllib.parse.quote(p_fwd, safe="/:").lower()
    return list(dict.fromkeys([p_fwd, p_bs, p_esc, p_uri]))


def clean_prompt(raw: str) -> str:
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, re.S)
    txt = m.group(1) if m else raw
    txt = re.sub(r"@\[[^\]]+\]", "[Quote/File]", txt)
    txt = " ".join(txt.split())
    return (txt[:100] + "...") if len(txt) > 100 else txt


def fmt_local(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone()
        return dt.strftime("%d %b %H:%M")
    except Exception:
        return iso_str[:16]


def load_room_registry(cwd: Path):
    """Load official room names from tools/telemetry_rooms.json and/or MASTER_BACKLOG.md."""
    strict_map = {}
    reg_file = cwd / "tools" / "telemetry_rooms.json"
    if reg_file.exists():
        try:
            data = json.loads(reg_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                strict_map = {k.strip(): str(v).strip() for k, v in data.items() if k.strip()}
        except Exception:
            pass

    backlog_map = {}
    for rel in ("docs/MASTER_BACKLOG.md", "prd/MASTER_BACKLOG.md"):
        bp = cwd / rel
        if bp.exists():
            txt = bp.read_text(encoding="utf-8", errors="ignore")
            for name, uid in re.findall(r"\[([^\]]+)\]\(conversation://([a-f0-9-]+)\)", txt):
                backlog_map[uid.strip()] = name.strip()

    return strict_map, backlog_map


def infer_room_label(uuid_str: str, turns: list, strict_map: dict, backlog_map: dict) -> str:
    if uuid_str in strict_map:
        return strict_map[uuid_str]
    if uuid_str in backlog_map:
        return backlog_map[uuid_str]
    first = (turns[0]["prompt"] if turns else "").lower()
    if "qc & audit agent" in first:
        return "QC & Audit Agent"
    if "docs & presentation agent" in first:
        return "Docs & Presentation Agent"
    if "master agent" in first or "master_backlog" in first:
        return "Master Agent"
    if first:
        short = re.sub(r"[^a-zA-Z0-9\s\-_]", "", turns[0]["prompt"]).strip()
        if short:
            return (short[:26] + "...") if len(short) > 26 else short
    return f"Room {uuid_str[:8]}"


def parse_transcript(path: Path, ws_needles: list = None):
    turns, cur = [], None
    matched_ws = False
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                if ws_needles and not matched_ws:
                    low_line = line.lower()
                    if any(n in low_line for n in ws_needles):
                        matched_ws = True
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                typ = obj.get("type")
                if typ == "USER_INPUT":
                    if cur is not None:
                        turns.append(cur)
                    raw = obj.get("content") or ""
                    cur = {
                        "turn": len(turns) + 1,
                        "time": fmt_local(obj.get("created_at", "")),
                        "time_iso": obj.get("created_at", ""),
                        "prompt": clean_prompt(raw),
                        "tools": [],
                        "total_ctx": 0,
                        "out_tok": 0,
                        "compacted": False,
                    }
                elif typ == "CHECKPOINT" and cur is not None:
                    cur["compacted"] = True
                    ctx = (obj.get("input_tokens") or 0) + (obj.get("cache_read_tokens") or 0)
                    if ctx > cur["total_ctx"]:
                        cur["total_ctx"] = ctx
                elif typ == "PLANNER_RESPONSE" and cur is not None:
                    ctx = (obj.get("input_tokens") or 0) + (obj.get("cache_read_tokens") or 0)
                    if ctx > cur["total_ctx"]:
                        cur["total_ctx"] = ctx
                    cur["out_tok"] += obj.get("output_tokens") or 0
                    for tc in (obj.get("tool_calls") or []):
                        name = tc.get("name")
                        if name and name not in cur["tools"]:
                            cur["tools"].append(name)
        if cur is not None:
            turns.append(cur)
    except Exception:
        return [], False

    prev = 0
    for t in turns:
        if t["total_ctx"] == 0:
            t["total_ctx"] = prev
        if prev > 0 and t["total_ctx"] < prev - 50000:
            t["compacted"] = True
            t["reset_from"] = round(prev / 1000)
            t["delta_ctx"] = t["total_ctx"]
        else:
            t["reset_from"] = 0
            raw_delta = t["total_ctx"] - prev if prev > 0 else t["total_ctx"]
            t["delta_ctx"] = max(0, raw_delta)
        prev = t["total_ctx"]

    return turns, matched_ws


def health_badge(now_k: int):
    if now_k >= 380:
        return ("COMPACT NOW", "red", "#DC2626")
    if now_k >= 250:
        return ("READY /COMPACT", "amber", "#D97706")
    return ("HEALTHY", "green", "#15803D")


def scan_rooms(brain_dir: Path, ws_needles: list, strict_map: dict, backlog_map: dict, include_all: bool):
    rooms = []
    if not brain_dir.exists():
        return rooms

    use_strict = bool(strict_map) and not include_all

    for log_file in sorted(brain_dir.glob("*/.system_generated/logs/transcript.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
        uuid_str = log_file.parents[2].name
        if use_strict and uuid_str not in strict_map:
            continue

        turns, matched_ws = parse_transcript(log_file, ws_needles)
        if not turns:
            continue
        if not include_all and not use_strict and ws_needles and not matched_ws:
            continue

        last_turn = turns[-1]
        just_compacted = bool(last_turn["compacted"]) and (
            last_turn["prompt"].strip().lower().startswith("/compact") or last_turn.get("reset_from", 0) == 0
        )
        now_tok = 0 if just_compacted else last_turn["total_ctx"]
        peak_tok = max(t["total_ctx"] for t in turns)
        comp_cnt = sum(1 for t in turns if t["compacted"] or t["delta_ctx"] < -50000)
        sum_ctx = sum(t["total_ctx"] for t in turns)
        sum_out = sum(t["out_tok"] for t in turns)
        now_k = round(now_tok / 1000)
        peak_k = round(peak_tok / 1000)
        status_txt, status_cls, status_hex = health_badge(now_k)

        rooms.append({
            "uuid": uuid_str,
            "short_id": uuid_str[:8],
            "label": infer_room_label(uuid_str, turns, strict_map, backlog_map),
            "turns_count": len(turns),
            "now_k": now_k,
            "peak_k": peak_k,
            "comp_cnt": comp_cnt,
            "sum_ctx": sum_ctx,
            "sum_out": sum_out,
            "status_txt": status_txt,
            "status_cls": status_cls,
            "status_hex": status_hex,
            "last_time": turns[-1]["time"],
            "turns": turns,
        })

    if use_strict:
        order = list(strict_map.keys())
        rooms.sort(key=lambda r: order.index(r["uuid"]) if r["uuid"] in order else 999)
    return rooms


def build_html(rooms: list, project_name: str, scope_label: str, live_mode: bool = False) -> str:
    now_str = datetime.now().strftime("%d %b %Y %H:%M:%S" if live_mode else "%d %b %Y %H:%M")
    total_chats = sum(r["turns_count"] for r in rooms)
    total_tokens_m = sum(r["sum_ctx"] + r["sum_out"] for r in rooms) / 1_000_000
    need_compact = sum(1 for r in rooms if r["now_k"] >= 380)
    ready_compact = sum(1 for r in rooms if 250 <= r["now_k"] < 380)

    def fmt_total(n: int) -> str:
        return f"{n / 1_000_000:.1f}M" if n >= 1_000_000 else f"{round(n / 1000)}K"

    cards_html = ""
    for r in rooms:
        col = r["status_hex"]
        pct_bar = 0 if r["now_k"] == 0 else min(100, max(3, round(r["now_k"] / 500 * 100)))
        tot_str = fmt_total(r["sum_ctx"] + r["sum_out"])
        cards_html += f"""
        <div class="agent-card" style="border-top: 4px solid {col};">
          <div class="agent-name" title="{html.escape(r['uuid'])}">{html.escape(r['label'])}</div>
          <div class="agent-id">{html.escape(r['uuid'])}</div>
          <div class="agent-nums">
            <div><div class="agent-now" style="color:{col};">{r['now_k']}K</div><div class="num-lbl">NOW</div></div>
            <div style="text-align:right;"><div class="agent-tot">{tot_str}</div><div class="num-lbl">TOTAL</div></div>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:{pct_bar}%; background:{col};"></div></div>
          <div class="status-strip" style="background:{col};">{r['status_txt']}</div>
          <div class="agent-meta-rows">
            <div class="meta-line"><span>Peak <strong>{r['peak_k']}K</strong></span><span>{r['turns_count']} turns</span></div>
            <div class="meta-line"><span>Compact {r['comp_cnt']}×</span><span>{html.escape(r['last_time'])}</span></div>
          </div>
        </div>"""

    all_rows = []
    for r in rooms:
        for t in r["turns"]:
            all_rows.append({
                "room": r["label"],
                "turn": t["turn"],
                "time": t["time"],
                "time_iso": t["time_iso"],
                "prompt": t["prompt"],
                "delta": t["delta_ctx"],
                "total": t["total_ctx"],
                "comp": t["compacted"],
                "reset_from": t.get("reset_from", 0),
            })

    rows_json = json.dumps(all_rows, ensure_ascii=False)
    room_opts = "".join(f'<option value="{html.escape(r["label"])}">{html.escape(r["label"])} ({r["turns_count"]})</option>' for r in rooms)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Telemetry Dashboard (0-Token) — {html.escape(project_name)}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #F5F2EB; color: #141413; font-family: "Segoe UI", system-ui, sans-serif; padding: 28px 24px; line-height: 1.5; }}
  .wrap {{ max-width: 1140px; margin: 0 auto; }}
  .head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #141413; padding-bottom: 14px; margin-bottom: 22px; gap: 12px; }}
  .kicker {{ font-family: Consolas, monospace; font-size: 11px; letter-spacing: 0.1em; text-transform: uppercase; color: #DC2626; font-weight: 700; }}
  h1 {{ font-family: Georgia, Cambria, serif; font-size: 28px; letter-spacing: -0.02em; margin-top: 4px; }}
  .meta {{ font-family: Consolas, monospace; font-size: 11px; color: #5A5750; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 20px; }}
  .kpi {{ background: #ECE8DD; border: 1px solid #CFC9BC; padding: 14px 16px; }}
  .kpi-lbl {{ font-family: Consolas, monospace; font-size: 10.5px; text-transform: uppercase; color: #5A5750; letter-spacing: 0.06em; }}
  .kpi-val {{ font-family: Georgia, serif; font-size: 28px; font-weight: 700; margin-top: 4px; }}
  .sec-title {{ font-family: Consolas, monospace; font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 700; border-bottom: 1.5px solid #141413; padding-bottom: 6px; margin: 24px 0 12px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }}
  .legend {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .pill-leg {{ font-family: Consolas, monospace; font-size: 10px; font-weight: 700; padding: 2px 7px; color: #FFF; }}
  .agent-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 12px; }}
  .agent-card {{ background: #FFFDF8; border: 1px solid #CFC9BC; padding: 14px; display: flex; flex-direction: column; }}
  .agent-name {{ font-weight: 700; font-size: 13.5px; line-height: 1.25; color: #141413; }}
  .agent-id {{ font-family: Consolas, monospace; font-size: 9px; color: #7A766D; margin-top: 3px; margin-bottom: 10px; word-break: break-all; line-height: 1.3; user-select: all; }}
  .agent-nums {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }}
  .agent-now {{ font-family: Consolas, monospace; font-size: 23px; font-weight: 700; line-height: 1.05; }}
  .agent-tot {{ font-family: Consolas, monospace; font-size: 23px; font-weight: 700; line-height: 1.05; color: #141413; opacity: 0.38; }}
  .num-lbl {{ font-family: Consolas, monospace; font-size: 9.5px; letter-spacing: 0.08em; color: #7A766D; margin-top: 2px; }}
  .bar-track {{ width: 100%; height: 6px; background: #E5E0D5; margin: 7px 0 8px; overflow: hidden; }}
  .bar-fill {{ height: 100%; }}
  .status-strip {{ font-family: Consolas, monospace; font-size: 10.5px; font-weight: 700; color: #FFFFFF; text-align: center; padding: 4px 6px; letter-spacing: 0.06em; margin-bottom: 10px; }}
  .agent-meta-rows {{ border-top: 1px solid #E5E0D5; padding-top: 8px; margin-top: auto; display: flex; flex-direction: column; gap: 3px; }}
  .meta-line {{ display: flex; justify-content: space-between; font-family: Consolas, monospace; font-size: 11px; color: #4A4843; white-space: nowrap; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; align-items: center; }}
  .controls select, .controls input[type="text"], .btn-rst {{ font-family: Consolas, monospace; font-size: 12px; padding: 6px 10px; background: #FFFDF8; border: 1px solid #B8B2A4; color: #141413; }}
  .controls input[type="text"] {{ flex: 1; min-width: 200px; }}
  .btn-rst {{ cursor: pointer; font-weight: 700; background: #ECE8DD; }}
  .btn-rst:hover {{ background: #141413; color: #F5F2EB; border-color: #141413; }}
  .summary-line {{ font-family: Consolas, monospace; font-size: 11px; color: #5A5750; margin-bottom: 8px; }}
  .tbl-wrap {{ max-height: 500px; overflow: auto; border: 1px solid #CFC9BC; background: #FFFDF8; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; table-layout: fixed; }}
  th {{ position: sticky; top: 0; background: #ECE8DD; font-family: Consolas, monospace; font-size: 10.5px; text-transform: uppercase; text-align: left; padding: 9px 10px; border-bottom: 1.5px solid #141413; cursor: pointer; user-select: none; white-space: nowrap; overflow: hidden; }}
  th:hover {{ background: #E0DACB; }}
  th .ic {{ color: #DC2626; margin-left: 4px; }}
  td {{ padding: 7px 10px; border-bottom: 1px solid #E2DDD1; vertical-align: top; overflow: hidden; text-overflow: ellipsis; }}
  tr:hover td {{ background: #F9F6EE; }}
  .num {{ font-family: Consolas, monospace; text-align: right; white-space: nowrap; }}
  .foot {{ margin-top: 22px; padding-top: 10px; border-top: 1px solid #CFC9BC; font-family: Consolas, monospace; font-size: 10.5px; color: #6B675E; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }}
  .live-bar {{ display: flex; align-items: center; gap: 10px; margin-top: 6px; justify-content: flex-end; }}
  .btn-ref {{ background: #141413; color: #F5F2EB; border: none; padding: 5px 12px; font-family: Consolas, monospace; font-size: 11px; font-weight: 700; letter-spacing: 0.05em; cursor: pointer; }}
  .btn-ref:hover {{ background: #DC2626; }}
  .auto-lbl {{ font-family: Consolas, monospace; font-size: 11px; color: #6B675E; display: inline-flex; align-items: center; gap: 5px; cursor: pointer; user-select: none; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="head">
    <div>
      <div class="kicker">MULTI-AGENT-OS · ZERO-TOKEN LOCAL TELEMETRY</div>
      <h1>{html.escape(project_name)}</h1>
    </div>
    <div style="text-align:right;">
      <div class="meta">Scope: {html.escape(scope_label)} · Generated: {now_str}</div>
      {('<div class="live-bar"><label class="auto-lbl"><input type="checkbox" id="autoRef" /> Auto 10s</label><button class="btn-ref" id="btnRefresh" onclick="location.reload()">&#x21BB; REFRESH</button></div>') if live_mode else ''}
    </div>
  </div>

  <div class="kpi-row">
    <div class="kpi"><div class="kpi-lbl">Active Agent Rooms</div><div class="kpi-val">{len(rooms)}</div></div>
    <div class="kpi"><div class="kpi-lbl">Total User Turns</div><div class="kpi-val">{total_chats:,}</div></div>
    <div class="kpi"><div class="kpi-lbl">Accumulated Tokens</div><div class="kpi-val">{total_tokens_m:.1f}M</div></div>
    <div class="kpi"><div class="kpi-lbl">Compact Alert (Ready / Urgent)</div><div class="kpi-val" style="color:{'#DC2626' if need_compact else ('#D97706' if ready_compact else '#15803D')};">{ready_compact} / {need_compact}</div></div>
  </div>

  <div class="sec-title">
    <span>Active Context Status per Agent Room</span>
    <span class="legend">
      <span class="pill-leg" style="background:#15803D;">&lt;250K HEALTHY</span>
      <span class="pill-leg" style="background:#D97706;">250K–380K READY /COMPACT</span>
      <span class="pill-leg" style="background:#DC2626;">&gt;380K COMPACT NOW</span>
    </span>
  </div>
  <div class="agent-grid">{cards_html or '<div class="agent-card">No matching room logs found yet. Run with --all to inspect all local Antigravity rooms.</div>'}</div>

  <div class="sec-title">
    <span>Context Tracker (Click Column Headers to Sort ▲ / ▼)</span>
  </div>
  <div class="controls">
    <select id="fRoom"><option value="ALL">All Rooms ({len(all_rows)})</option>{room_opts}</select>
    <select id="fCat">
      <option value="all">All Load Categories</option>
      <option value="heavy">Heavy (Delta ≥ 10K)</option>
      <option value="med">Medium (4K – 10K)</option>
      <option value="light">Light (&lt; 4K)</option>
      <option value="compact">Compaction (⚡)</option>
    </select>
    <input id="fSearch" type="text" placeholder="Search prompt text or room name..." />
    <button class="btn-rst" id="btnReset">RESET</button>
  </div>
  <div class="summary-line" id="sumLine"></div>
  <div class="tbl-wrap">
    <table>
      <colgroup>
        <col style="width: 195px;" />
        <col style="width: 56px;" />
        <col style="width: 110px;" />
        <col />
        <col style="width: 100px;" />
        <col style="width: 155px;" />
      </colgroup>
      <thead>
        <tr>
          <th data-sort="room">Room <span class="ic">↕</span></th>
          <th data-sort="turn"># <span class="ic">↕</span></th>
          <th data-sort="time_iso">Time <span class="ic">▼</span></th>
          <th>Prompt</th>
          <th data-sort="delta" class="num">Delta <span class="ic">↕</span></th>
          <th data-sort="total" class="num">Total Context <span class="ic">↕</span></th>
        </tr>
      </thead>
      <tbody id="tb"></tbody>
    </table>
  </div>

  <div class="foot">
    <span>MULTI-AGENT-OS · BAY SYAWALA - BAYHUB.ID</span>
    <span>0 AI TOKENS CONSUMED · 100% LOCAL PYTHON</span>
  </div>
</div>
<script>
  const ROWS = {rows_json};
  const fRoom = document.getElementById("fRoom");
  const fCat = document.getElementById("fCat");
  const fSearch = document.getElementById("fSearch");
  const btnReset = document.getElementById("btnReset");
  const sumLine = document.getElementById("sumLine");
  const tb = document.getElementById("tb");
  const ths = Array.from(document.querySelectorAll("th[data-sort]"));

  let sortKey = "time_iso";
  let sortDir = "desc";

  function esc(s) {{ return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }}

  function render() {{
    ths.forEach(th => {{
      const ic = th.querySelector(".ic");
      ic.textContent = th.dataset.sort === sortKey ? (sortDir === "desc" ? "▼" : "▲") : "↕";
    }});

    const rm = fRoom.value, cat = fCat.value, q = fSearch.value.trim().toLowerCase();
    let list = ROWS.filter(r => {{
      if (rm !== "ALL" && r.room !== rm) return false;
      if (cat === "heavy" && !(r.delta >= 10000)) return false;
      if (cat === "med" && !(r.delta >= 4000 && r.delta < 10000)) return false;
      if (cat === "light" && !(r.delta >= 0 && r.delta < 4000)) return false;
      if (cat === "compact" && !r.comp) return false;
      if (q && !(r.prompt + " " + r.room + " #" + r.turn).toLowerCase().includes(q)) return false;
      return true;
    }});

    const mul = sortDir === "desc" ? -1 : 1;
    list.sort((a, b) => {{
      if (sortKey === "room" || sortKey === "time_iso") return mul * String(a[sortKey] || "").localeCompare(String(b[sortKey] || ""));
      return mul * ((a[sortKey] || 0) - (b[sortKey] || 0));
    }});

    const shown = list.slice(0, 350);
    sumLine.textContent = `Showing ${{shown.length}} of ${{list.length}} matching turns (Total ${{ROWS.length}} turns) · Sort: ${{sortKey}} (${{sortDir.toUpperCase()}})`;

    tb.innerHTML = shown.map(r => `<tr>
      <td style="font-family:Consolas,monospace;font-size:11px;font-weight:700;white-space:nowrap;">${{esc(r.room)}}</td>
      <td style="font-family:Consolas,monospace;color:#6B675E;">#${{r.turn}}</td>
      <td style="font-family:Consolas,monospace;color:#6B675E;white-space:nowrap;">${{esc(r.time)}}</td>
      <td>${{esc(r.prompt)}}${{r.comp ? ` <span style="background:#15803D;color:#FFF;font-family:Consolas,monospace;font-size:10px;padding:1px 5px;font-weight:700;">COMPACT${{r.reset_from ? ' · reset ' + r.reset_from + 'K' : ''}}</span>` : ''}}</td>
      <td class="num" style="font-weight:700;color:${{r.delta >= 10000 ? '#DC2626' : (r.delta >= 4000 ? '#D97706' : '#141413')}};">+${{r.delta.toLocaleString()}}</td>
      <td class="num">${{r.total.toLocaleString()}} (${{(r.total/1000).toFixed(1)}}K)</td>
    </tr>`).join("") || '<tr><td colspan="6" style="text-align:center;padding:20px;color:#6B675E;">No matching turns found.</td></tr>';
  }}

  ths.forEach(th => th.addEventListener("click", () => {{
    const k = th.dataset.sort;
    if (sortKey === k) sortDir = sortDir === "desc" ? "asc" : "desc";
    else {{ sortKey = k; sortDir = "desc"; }}
    render();
  }}));
  fRoom.addEventListener("change", render);
  fCat.addEventListener("change", render);
  fSearch.addEventListener("input", render);
  btnReset.addEventListener("click", () => {{ fRoom.value = "ALL"; fCat.value = "all"; fSearch.value = ""; sortKey = "time_iso"; sortDir = "desc"; render(); }});
  const autoRef = document.getElementById("autoRef");
  if (autoRef) {{
    let refTimer = null;
    const setAuto = (on) => {{
      localStorage.setItem("maos_auto_ref", on ? "1" : "0");
      if (refTimer) clearInterval(refTimer);
      if (on) refTimer = setInterval(() => location.reload(), 10000);
    }};
    autoRef.checked = localStorage.getItem("maos_auto_ref") === "1";
    setAuto(autoRef.checked);
    autoRef.addEventListener("change", () => setAuto(autoRef.checked));
  }}
  render();
</script>
</body>
</html>"""


def generate_dashboard(project_root: Path, include_all: bool, live_mode: bool = False):
    project_name = project_root.name
    ws_needles = build_workspace_needles(project_root)
    brain_dir = Path.home() / ".gemini" / "antigravity" / "brain"
    strict_map, backlog_map = load_room_registry(project_root)

    rooms = scan_rooms(brain_dir, ws_needles, strict_map, backlog_map, include_all=include_all)
    if include_all:
        scope_label = "All Local Rooms"
    elif strict_map:
        scope_label = f"Registered Team ({len(strict_map)} Rooms via tools/telemetry_rooms.json)"
    else:
        scope_label = f"Workspace ({project_name})"

    if not rooms and not include_all:
        rooms = scan_rooms(brain_dir, [], {}, backlog_map, include_all=True)[:8]
        scope_label = "Recent Local Rooms (fallback)"

    return rooms, project_name, scope_label, build_html(rooms, project_name, scope_label, live_mode=live_mode)


def serve_live(project_root: Path, include_all: bool, port: int, no_open: bool):
    class TelemetryHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/", "/index.html") and not self.path.startswith("/?"):
                self.send_response(404)
                self.end_headers()
                return
            _, _, _, html_doc = generate_dashboard(project_root, include_all=include_all, live_mode=True)
            body = html_doc.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.TCPServer(("127.0.0.1", port), TelemetryHandler)
    except OSError:
        httpd = socketserver.TCPServer(("127.0.0.1", 0), TelemetryHandler)

    actual_port = httpd.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print("========== TELEMETRY LIVE SERVER (0 TOKEN) ==========")
    print(f"Project : {project_root.name}")
    print(f"URL     : {url}")
    print("Controls: Click [REFRESH] or check [Auto 10s] in browser. Press Ctrl+C to stop.")
    if not no_open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nLive telemetry server stopped.")
    finally:
        httpd.server_close()


def main():
    parser = argparse.ArgumentParser(description="Zero-Token Local Context Telemetry Dashboard (multi-agent-os)")
    parser.add_argument("--all", action="store_true", help="Scan all Antigravity rooms on this machine (ignore registry/workspace filter)")
    parser.add_argument("--serve", action="store_true", help="Start live local HTTP server with 1-click Refresh & Auto-10s")
    parser.add_argument("--port", type=int, default=8765, help="Port for --serve mode (default: 8765, auto-fallback if busy)")
    parser.add_argument("--out", default="docs/telemetry_dashboard.html", help="Output HTML file path inside project")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open browser after generating HTML")
    args = parser.parse_args()

    project_root = detect_project_root()

    if args.serve:
        serve_live(project_root, include_all=args.all, port=args.port, no_open=args.no_open)
        return

    rooms, project_name, scope_label, html_doc = generate_dashboard(project_root, include_all=args.all, live_mode=False)

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = project_root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_doc, encoding="utf-8")

    print("========== TELEMETRY DASHBOARD (0 TOKEN) ==========")
    print(f"Project : {project_name}")
    print(f"Rooms   : {len(rooms)} rooms detected ({scope_label})")
    for r in rooms:
        print(f"  - {r['label']:26s} | Now: {r['now_k']:3d}K | Peak: {r['peak_k']:3d}K | Turns: {r['turns_count']:3d} | {r['status_txt']}")
    print(f"Output  : {out_path.resolve()}")

    if not args.no_open:
        webbrowser.open(out_path.resolve().as_uri())


if __name__ == "__main__":
    main()
