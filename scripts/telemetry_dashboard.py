#!/usr/bin/env python3
"""
Zero-Token Local Context Telemetry Dashboard (multi-agent-os v1.1)
Author: Bay Syawala - BayHub.id

Usage (from any project root, 0 AI tokens):
    python tools/telemetry_dashboard.py
    python tools/telemetry_dashboard.py --all
    python tools/telemetry_dashboard.py --out docs/telemetry_dashboard.html --no-open
"""

import argparse
import html
import json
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
        return ("WAJIB /COMPACT", "red", "#DC2626")
    if now_k >= 250:
        return ("SIAP /COMPACT", "amber", "#D97706")
    return ("AMAN", "green", "#15803D")


def scan_rooms(brain_dir: Path, project_name: str, strict_map: dict, backlog_map: dict, include_all: bool):
    rooms = []
    if not brain_dir.exists():
        return rooms

    proj_lower = project_name.lower()
    use_strict = bool(strict_map) and not include_all

    for log_file in sorted(brain_dir.glob("*/.system_generated/logs/transcript.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True):
        uuid_str = log_file.parents[2].name
        if use_strict and uuid_str not in strict_map:
            continue

        turns, matched_ws = parse_transcript(log_file, proj_lower)
        if not turns:
            continue
        if not include_all and not use_strict and proj_lower and not matched_ws:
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


def build_html(rooms: list, project_name: str, scope_label: str) -> str:
    now_str = datetime.now().strftime("%d %b %Y %H:%M")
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
            <div class="meta-line"><span>Peak <strong>{r['peak_k']}K</strong></span><span>{r['turns_count']} chat</span></div>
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
<html lang="id">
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
  select, input, .btn-rst {{ font-family: Consolas, monospace; font-size: 12px; padding: 6px 10px; background: #FFFDF8; border: 1px solid #B8B2A4; color: #141413; }}
  input {{ flex: 1; min-width: 200px; }}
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
    <div class="kpi"><div class="kpi-lbl">Compact Alert (Siap / Wajib)</div><div class="kpi-val" style="color:{'#DC2626' if need_compact else ('#D97706' if ready_compact else '#15803D')};">{ready_compact} / {need_compact}</div></div>
  </div>

  <div class="sec-title">
    <span>Status Konteks Aktif per Agent Room</span>
    <span class="legend">
      <span class="pill-leg" style="background:#15803D;">&lt;250K AMAN</span>
      <span class="pill-leg" style="background:#D97706;">250K–380K SIAP /COMPACT</span>
      <span class="pill-leg" style="background:#DC2626;">&gt;380K WAJIB /COMPACT</span>
    </span>
  </div>
  <div class="agent-grid">{cards_html or '<div class="agent-card">Belum ada log room yang cocok. Jalankan dengan --all untuk melihat semua room lokal.</div>'}</div>

  <div class="sec-title">
    <span>Context Tracker (Klik Header Kolom untuk Sort ▲ / ▼)</span>
  </div>
  <div class="controls">
    <select id="fRoom"><option value="ALL">Semua Room ({len(all_rows)})</option>{room_opts}</select>
    <select id="fCat">
      <option value="all">Semua Kategori Beban</option>
      <option value="heavy">Boros (Delta ≥ 10K)</option>
      <option value="med">Sedang (4K – 10K)</option>
      <option value="light">Ringan (&lt; 4K)</option>
      <option value="compact">Compaction (⚡)</option>
    </select>
    <input id="fSearch" type="text" placeholder="Cari isi chat atau nama room..." />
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
          <th data-sort="time_iso">Waktu <span class="ic">▼</span></th>
          <th>Isi Obrolan</th>
          <th data-sort="delta" class="num">Delta <span class="ic">↕</span></th>
          <th data-sort="total" class="num">Total Konteks <span class="ic">↕</span></th>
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
    sumLine.textContent = `Menampilkan ${{shown.length}} dari ${{list.length}} giliran cocok (Total ${{ROWS.length}} giliran) · Sort: ${{sortKey}} (${{sortDir.toUpperCase()}})`;

    tb.innerHTML = shown.map(r => `<tr>
      <td style="font-family:Consolas,monospace;font-size:11px;font-weight:700;white-space:nowrap;">${{esc(r.room)}}</td>
      <td style="font-family:Consolas,monospace;color:#6B675E;">#${{r.turn}}</td>
      <td style="font-family:Consolas,monospace;color:#6B675E;white-space:nowrap;">${{esc(r.time)}}</td>
      <td>${{esc(r.prompt)}}${{r.comp ? ` <span style="background:#15803D;color:#FFF;font-family:Consolas,monospace;font-size:10px;padding:1px 5px;font-weight:700;">COMPACT${{r.reset_from ? ' · reset ' + r.reset_from + 'K' : ''}}</span>` : ''}}</td>
      <td class="num" style="font-weight:700;color:${{r.delta >= 10000 ? '#DC2626' : (r.delta >= 4000 ? '#D97706' : '#141413')}};">+${{r.delta.toLocaleString()}}</td>
      <td class="num">${{r.total.toLocaleString()}} (${{(r.total/1000).toFixed(1)}}K)</td>
    </tr>`).join("") || '<tr><td colspan="6" style="text-align:center;padding:20px;color:#6B675E;">Tidak ada data yang cocok.</td></tr>';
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
  render();
</script>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="Zero-Token Local Context Telemetry Dashboard (multi-agent-os)")
    parser.add_argument("--all", action="store_true", help="Scan all Antigravity rooms on this machine (ignore registry/workspace filter)")
    parser.add_argument("--out", default="docs/telemetry_dashboard.html", help="Output HTML file path inside project")
    parser.add_argument("--no-open", action="store_true", help="Do not auto-open browser after generating HTML")
    args = parser.parse_args()

    cwd = Path.cwd()
    project_name = cwd.name
    brain_dir = Path.home() / ".gemini" / "antigravity" / "brain"
    strict_map, backlog_map = load_room_registry(cwd)

    rooms = scan_rooms(brain_dir, project_name, strict_map, backlog_map, include_all=args.all)
    if args.all:
        scope_label = "All Local Rooms"
    elif strict_map:
        scope_label = f"Registered Team ({len(strict_map)} Rooms via tools/telemetry_rooms.json)"
    else:
        scope_label = f"Workspace ({project_name})"

    if not rooms and not args.all:
        rooms = scan_rooms(brain_dir, project_name, {}, backlog_map, include_all=True)[:8]
        scope_label = "Recent Local Rooms (fallback)"

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_html(rooms, project_name, scope_label), encoding="utf-8")

    print("========== TELEMETRY DASHBOARD (0 TOKEN) ==========")
    print(f"Project : {project_name}")
    print(f"Rooms   : {len(rooms)} room terdeteksi ({scope_label})")
    for r in rooms:
        print(f"  - {r['label']:26s} | Now: {r['now_k']:3d}K | Peak: {r['peak_k']:3d}K | Chat: {r['turns_count']:3d} | {r['status_txt']}")
    print(f"Output  : {out_path.resolve()}")

    if not args.no_open:
        webbrowser.open(out_path.resolve().as_uri())


if __name__ == "__main__":
    main()
