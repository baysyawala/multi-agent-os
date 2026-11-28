#!/usr/bin/env python3
"""
Zero-Token Local Context Telemetry Dashboard (multi-agent-os)
Author: Bay Syawala - BayHub.id

Usage (from any project root, 0 AI tokens):
    python tools/telemetry_dashboard.py
    python tools/telemetry_dashboard.py --all
    python tools/telemetry_dashboard.py --out docs/telemetry_dashboard.html --no-open
"""

import argparse
import html
import json
import os
import re
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path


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
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00")) + timedelta(hours=7)
        return dt.strftime("%d %b %H:%M")
    except Exception:
        return iso_str[:16]


def infer_room_label(uuid_str: str, turns: list) -> str:
    first = (turns[0]["prompt"] if turns else "").lower()
    if "qc & audit agent" in first:
        return "QC & Audit Agent"
    if "docs & presentation agent" in first:
        return "Docs & Presentation Agent"
    if "master agent" in first or "master_backlog" in first:
        return "Master Agent"
    if "prd_01" in first or "scraping" in first:
        return f"Builder Room ({uuid_str[:6]})"
    if first:
        short = re.sub(r"[^a-zA-Z0-9\s\-_]", "", turns[0]["prompt"]).strip()
        if short:
            return (short[:26] + "...") if len(short) > 26 else short
    return f"Room {uuid_str[:8]}"


def parse_transcript(path: Path, proj_lower: str = ""):
    turns, cur = [], None
    matched_ws = False
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                if proj_lower and not matched_ws and proj_lower in line.lower():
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
        t["delta_ctx"] = t["total_ctx"] - prev if prev > 0 else t["total_ctx"]
        prev = t["total_ctx"]

    return turns, matched_ws


def health_badge(now_k: int):
    if now_k >= 380:
        return ("WAJIB /COMPACT", "red")
    if now_k >= 250:
        return ("SIAP /COMPACT", "amber")
    return ("AMAN", "green")


def scan_rooms(brain_dir: Path, project_name: str, include_all: bool):
    rooms = []
    if not brain_dir.exists():
        return rooms

    proj_lower = project_name.lower()
    for log_file in sorted(brain_dir.glob("*/.system_generated/logs/transcript.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
        uuid_str = log_file.parents[2].name
        turns, matched_ws = parse_transcript(log_file, proj_lower)
        if not turns:
            continue
        if not include_all and proj_lower and not matched_ws:
            continue

        now_tok = turns[-1]["total_ctx"]
        peak_tok = max(t["total_ctx"] for t in turns)
        comp_cnt = sum(1 for t in turns if t["compacted"] or t["delta_ctx"] < -50000)
        sum_ctx = sum(t["total_ctx"] for t in turns)
        sum_out = sum(t["out_tok"] for t in turns)
        now_k = round(now_tok / 1000)
        peak_k = round(peak_tok / 1000)
        status_txt, status_cls = health_badge(now_k)

        rooms.append({
            "uuid": uuid_str,
            "short_id": uuid_str[:8],
            "label": infer_room_label(uuid_str, turns),
            "turns_count": len(turns),
            "now_k": now_k,
            "peak_k": peak_k,
            "comp_cnt": comp_cnt,
            "sum_ctx": sum_ctx,
            "sum_out": sum_out,
            "status_txt": status_txt,
            "status_cls": status_cls,
            "last_time": turns[-1]["time"],
            "turns": turns,
        })
    return rooms


def build_html(rooms: list, project_name: str, scope_label: str) -> str:
    now_str = datetime.now().strftime("%d %b %Y %H:%M")
    total_chats = sum(r["turns_count"] for r in rooms)
    total_tokens_m = sum(r["sum_ctx"] + r["sum_out"] for r in rooms) / 1_000_000
    need_compact = sum(1 for r in rooms if r["now_k"] >= 380)

    cards_html = ""
    for r in rooms:
        badge_style = {
            "green": "color:#245B43; background:#E4F0EA; border-color:#245B43;",
            "amber": "color:#9A6318; background:#F5ECD9; border-color:#9A6318;",
            "red": "color:#C23B22; background:#F7E5E1; border-color:#C23B22;",
        }[r["status_cls"]]
        cards_html += f"""
        <div class="agent-card">
          <div class="agent-head">
            <span class="agent-name" title="{html.escape(r['uuid'])}">{html.escape(r['label'])}</span>
            <span class="badge" style="{badge_style}">{r['status_txt']}</span>
          </div>
          <div class="agent-now">{r['now_k']}K <span class="unit">Now</span></div>
          <div class="agent-meta">Peak {r['peak_k']}K · {r['turns_count']} chat · Compact {r['comp_cnt']}×</div>
          <div class="agent-id">UUID: {r['short_id']}… · Last: {html.escape(r['last_time'])}</div>
        </div>"""

    all_rows = []
    for r in rooms:
        for t in r["turns"]:
            all_rows.append({
                "room": r["label"],
                "turn": t["turn"],
                "time": t["time"],
                "prompt": t["prompt"],
                "delta": t["delta_ctx"],
                "total": t["total_ctx"],
                "comp": t["compacted"] or t["delta_ctx"] < -50000,
            })

    rows_json = json.dumps(all_rows, ensure_ascii=False)
    room_opts = "".join(f'<option value="{html.escape(r["label"])}">{html.escape(r["label"])} ({r["turns_count"]})</option>' for r in rooms)

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Telemetry Dashboard (0-Token) — {html.escape(project_name)}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #F5F2EB; color: #141413; font-family: "Segoe UI", system-ui, sans-serif; padding: 28px 24px; line-height: 1.5; }}
  .wrap {{ max-width: 1120px; margin: 0 auto; }}
  .head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #141413; padding-bottom: 14px; margin-bottom: 22px; gap: 12px; }}
  .kicker {{ font-family: Consolas, monospace; font-size: 11px; letter-spacing: 0.1em; text-transform: uppercase; color: #C23B22; font-weight: 700; }}
  h1 {{ font-family: Georgia, Cambria, serif; font-size: 28px; letter-spacing: -0.02em; margin-top: 4px; }}
  .meta {{ font-family: Consolas, monospace; font-size: 11px; color: #5A5750; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 20px; }}
  .kpi {{ background: #ECE8DD; border: 1px solid #CFC9BC; padding: 14px 16px; }}
  .kpi-lbl {{ font-family: Consolas, monospace; font-size: 10.5px; text-transform: uppercase; color: #5A5750; letter-spacing: 0.06em; }}
  .kpi-val {{ font-family: Georgia, serif; font-size: 28px; font-weight: 700; margin-top: 4px; }}
  .sec-title {{ font-family: Consolas, monospace; font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 700; border-bottom: 1px solid #CFC9BC; padding-bottom: 6px; margin: 24px 0 12px; }}
  .agent-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 12px; }}
  .agent-card {{ background: #FFFDF8; border: 1px solid #CFC9BC; padding: 14px; }}
  .agent-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }}
  .agent-name {{ font-weight: 700; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .badge {{ font-family: Consolas, monospace; font-size: 9.5px; font-weight: 700; padding: 2px 6px; border: 1px solid; white-space: nowrap; }}
  .agent-now {{ font-family: Consolas, monospace; font-size: 24px; font-weight: 700; }}
  .agent-now .unit {{ font-size: 12px; font-weight: 400; color: #6B675E; }}
  .agent-meta {{ font-family: Consolas, monospace; font-size: 11.5px; color: #4A4843; margin-top: 4px; }}
  .agent-id {{ font-family: Consolas, monospace; font-size: 10px; color: #7A766D; margin-top: 4px; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }}
  select, input {{ font-family: Consolas, monospace; font-size: 12px; padding: 6px 10px; background: #FFFDF8; border: 1px solid #CFC9BC; color: #141413; }}
  input {{ flex: 1; min-width: 220px; }}
  .tbl-wrap {{ max-height: 480px; overflow: auto; border: 1px solid #CFC9BC; background: #FFFDF8; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th {{ position: sticky; top: 0; background: #ECE8DD; font-family: Consolas, monospace; font-size: 10.5px; text-transform: uppercase; text-align: left; padding: 8px 10px; border-bottom: 1.5px solid #141413; cursor: pointer; }}
  td {{ padding: 7px 10px; border-bottom: 1px solid #E2DDD1; vertical-align: top; }}
  .num {{ font-family: Consolas, monospace; text-align: right; white-space: nowrap; }}
  .foot {{ margin-top: 22px; padding-top: 10px; border-top: 1px solid #CFC9BC; font-family: Consolas, monospace; font-size: 10.5px; color: #6B675E; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="head">
    <div>
      <div class="kicker">MULTI-AGENT-OS · ZERO-TOKEN LOCAL TELEMETRY</div>
      <h1>{html.escape(project_name)}</h1>
    </div>
    <div class="meta">Scope: {html.escape(scope_label)} · Generated: {now_str}</div>
  </div>

  <div class="kpi-row">
    <div class="kpi"><div class="kpi-lbl">Active Agent Rooms</div><div class="kpi-val">{len(rooms)}</div></div>
    <div class="kpi"><div class="kpi-lbl">Total User Turns</div><div class="kpi-val">{total_chats:,}</div></div>
    <div class="kpi"><div class="kpi-lbl">Accumulated Tokens</div><div class="kpi-val">{total_tokens_m:.1f}M</div></div>
    <div class="kpi"><div class="kpi-lbl">Rooms &gt;380K (Compact Now)</div><div class="kpi-val" style="color:{'#C23B22' if need_compact else '#245B43'};">{need_compact}</div></div>
  </div>

  <div class="sec-title">Status Konteks Aktif per Room (🟢 &lt;250K Aman · 🟡 250K–380K Siap /compact · 🔴 &gt;380K Wajib /compact)</div>
  <div class="agent-grid">{cards_html or '<div class="agent-card">Belum ada log room yang cocok untuk workspace ini. Jalankan dengan --all untuk melihat semua room lokal.</div>'}</div>

  <div class="sec-title">Context Tracker (Per Giliran Chat)</div>
  <div class="controls">
    <select id="fRoom"><option value="ALL">Semua Room ({len(all_rows)})</option>{room_opts}</select>
    <input id="fSearch" type="text" placeholder="Cari isi chat..." />
  </div>
  <div class="tbl-wrap">
    <table>
      <thead><tr><th>Room</th><th>#</th><th>Waktu</th><th>Isi Obrolan</th><th class="num">Delta</th><th class="num">Total Konteks</th></tr></thead>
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
  const fSearch = document.getElementById("fSearch");
  const tb = document.getElementById("tb");
  function esc(s) {{ return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }}
  function render() {{
    const rm = fRoom.value, q = fSearch.value.trim().toLowerCase();
    const list = ROWS.filter(r => (rm === "ALL" || r.room === rm) && (!q || (r.prompt + " " + r.room).toLowerCase().includes(q)))
      .sort((a, b) => b.delta - a.delta).slice(0, 300);
    tb.innerHTML = list.map(r => `<tr>
      <td style="font-family:Consolas,monospace;font-size:11px;white-space:nowrap;">${{esc(r.room)}}</td>
      <td style="font-family:Consolas,monospace;color:#6B675E;">#${{r.turn}}</td>
      <td style="font-family:Consolas,monospace;color:#6B675E;white-space:nowrap;">${{esc(r.time)}}</td>
      <td>${{esc(r.prompt)}}${{r.comp ? ' <strong style="color:#C23B22;">[COMPACT]</strong>' : ''}}</td>
      <td class="num" style="color:${{r.comp ? '#245B43' : (r.delta >= 10000 ? '#C23B22' : '#141413')}};">${{r.delta >= 0 ? '+' : ''}}${{r.delta.toLocaleString()}}</td>
      <td class="num">${{r.total.toLocaleString()}} (${{(r.total/1000).toFixed(1)}}K)</td>
    </tr>`).join("") || '<tr><td colspan="6" style="text-align:center;padding:20px;color:#6B675E;">Tidak ada data.</td></tr>';
  }}
  fRoom.addEventListener("change", render);
  fSearch.addEventListener("input", render);
  render();
</script>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="Zero-Token Local Context Telemetry Dashboard (multi-agent-os)")
    parser.add_argument("--all", action="store_true", help="Scan all Antigravity rooms on this machine (ignore workspace filter)")
    parser.add_argument("--out", default="docs/telemetry_dashboard.html", help="Output HTML file path inside project")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open browser after generating HTML")
    args = parser.parse_args()

    cwd = Path.cwd()
    project_name = cwd.name
    brain_dir = Path.home() / ".gemini" / "antigravity" / "brain"

    rooms = scan_rooms(brain_dir, project_name, include_all=args.all)
    scope_label = "All Local Rooms" if args.all else f"Workspace ({project_name})"
    if not rooms and not args.all:
        rooms = scan_rooms(brain_dir, project_name, include_all=True)[:8]
        scope_label = "Recent Local Rooms (fallback)"

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_html(rooms, project_name, scope_label), encoding="utf-8")

    print(f"========== TELEMETRY DASHBOARD (0 TOKEN) ==========")
    print(f"Project : {project_name}")
    print(f"Rooms   : {len(rooms)} room terdeteksi ({scope_label})")
    for r in rooms:
        print(f"  - {r['label']:26s} | Now: {r['now_k']:3d}K | Peak: {r['peak_k']:3d}K | Chat: {r['turns_count']:3d} | {r['status_txt']}")
    print(f"Output  : {out_path.resolve()}")

    if not args.no_open:
        webbrowser.open(out_path.resolve().as_uri())


if __name__ == "__main__":
    main()
