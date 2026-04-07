from __future__ import annotations
from flask import Blueprint, request, redirect, session, Response
from datetime import datetime, date
from datetime_utils import human_dt_sv
import json
import os
import csv
from io import StringIO

LOG_PATH = os.path.join("data", "personalliggare.jsonl")
PERSONAL_PATH = os.path.join("data", "personal.json")

personalliggare_clock_bp = Blueprint("personalliggare_clock", __name__)

def _ensure_data_dir():
    os.makedirs("data", exist_ok=True)

def _now_iso():
    return datetime.now().isoformat(timespec="seconds")

def _today_str():
    return date.today().isoformat()

def _mask_pnr(pnr: str) -> str:
    if not pnr or len(pnr) < 4:
        return "****"
    return "****" + pnr[-4:]

def _load_personal() -> list:
    if not os.path.exists(PERSONAL_PATH):
        return []
    try:
        with open(PERSONAL_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def _save_personal(persons: list):
    _ensure_data_dir()
    with open(PERSONAL_PATH, "w", encoding="utf-8") as f:
        json.dump(persons, f, ensure_ascii=False, indent=2)

def _get_active_persons() -> list:
    return [p for p in _load_personal() if p.get("active", False)]

def _get_person_by_pnr(pnr: str) -> dict | None:
    for p in _load_personal():
        if p.get("pnr") == pnr:
            return p
    return None

def _get_person_by_id(person_id: str) -> dict | None:
    for p in _load_personal():
        if p.get("id") == person_id:
            return p
    return None

def _append_event(event: dict):
    _ensure_data_dir()
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

def _read_all_events() -> list:
    events = []
    if not os.path.exists(LOG_PATH):
        return events
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    events.append(json.loads(line))
                except:
                    pass
    return events

def _get_today_events() -> list:
    today = _today_str()
    all_events = _read_all_events()
    return [e for e in all_events if e.get("ts_iso", "").startswith(today)]

def _get_active_in(pnr: str) -> dict | None:
    all_events = _read_all_events()
    pnr_events = [e for e in all_events if e.get("pnr") == pnr]
    pnr_events.sort(key=lambda x: x.get("ts_iso", ""))
    
    active_in = None
    for e in pnr_events:
        if e.get("action") == "IN":
            active_in = e
        elif e.get("action") == "UT":
            active_in = None
    return active_in

def _build_today_sessions() -> list:
    today = _today_str()
    all_events = _read_all_events()
    today_events = [e for e in all_events if e.get("ts_iso", "").startswith(today)]
    today_events.sort(key=lambda x: x.get("ts_iso", ""))
    
    sessions_by_pnr = {}
    for e in today_events:
        pnr = e.get("pnr", "")
        if pnr not in sessions_by_pnr:
            sessions_by_pnr[pnr] = {"name": e.get("name", ""), "pnr": pnr, "pnr_masked": _mask_pnr(pnr), "ins": [], "outs": []}
        if e.get("action") == "IN":
            sessions_by_pnr[pnr]["ins"].append(e)
            sessions_by_pnr[pnr]["name"] = e.get("name", "") or sessions_by_pnr[pnr]["name"]
        elif e.get("action") == "UT":
            sessions_by_pnr[pnr]["outs"].append(e)
    
    result = []
    for pnr, data in sessions_by_pnr.items():
        ins = data["ins"]
        outs = data["outs"]
        for i, in_event in enumerate(ins):
            out_event = outs[i] if i < len(outs) else None
            in_time = human_dt_sv(in_event.get("ts_iso", ""))
            out_time = human_dt_sv(out_event.get("ts_iso", "")) if out_event else None
            status = "Klar" if out_event else "Pågående"
            result.append({
                "name": data["name"],
                "pnr_masked": data["pnr_masked"],
                "pass_id": in_event.get("pass_id", "Arbetspass"),
                "in_time": in_time,
                "out_time": out_time or "–",
                "status": status
            })
    return result

def _get_current_pass():
    hour = datetime.now().hour
    if hour < 10:
        return "Morgon"
    elif hour < 14:
        return "Förmiddag"
    elif hour < 18:
        return "Eftermiddag"
    else:
        return "Kväll"

def _html_page(msg: str = "", msg_type: str = "ok", selected_pnr: str = ""):
    def esc(s):
        return (s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

    current_pass = _get_current_pass()
    today_sessions = _build_today_sessions()
    active_persons = _get_active_persons()
    
    active_in_info = None
    if selected_pnr:
        active_in = _get_active_in(selected_pnr)
        if active_in:
            active_in_info = human_dt_sv(active_in.get("ts_iso", ""))
    
    sessions_html = ""
    if today_sessions:
        sessions_html = """
        <table style="width:100%;border-collapse:collapse;margin-top:10px;">
            <tr style="background:#f0f0f0;"><th style="padding:8px;text-align:left;">Namn</th><th>Pnr</th><th>Pass</th><th>IN</th><th>UT</th><th>Status</th></tr>
        """
        for s in today_sessions:
            status_color = "#217A4A" if s["status"] == "Klar" else "#e67e22"
            sessions_html += f"""
            <tr style="border-bottom:1px solid #ddd;">
                <td style="padding:8px;">{esc(s['name'])}</td>
                <td style="padding:8px;">{esc(s['pnr_masked'])}</td>
                <td style="padding:8px;">{esc(s.get('pass_id', 'Arbetspass'))}</td>
                <td style="padding:8px;">{esc(s['in_time'])}</td>
                <td style="padding:8px;">{esc(s['out_time'])}</td>
                <td style="padding:8px;color:{status_color};font-weight:600;">{esc(s['status'])}</td>
            </tr>
            """
        sessions_html += "</table>"
    else:
        sessions_html = "<div style='color:#666;'>Inga stämplingar idag ännu.</div>"

    person_options = '<option value="">-- Välj person --</option>'
    for p in active_persons:
        pnr = p.get("pnr", "")
        name = p.get("name", "")
        masked = _mask_pnr(pnr)
        selected = "selected" if pnr == selected_pnr else ""
        person_options += f'<option value="{esc(pnr)}" {selected}>{esc(name)} ({masked})</option>'
    
    if not active_persons:
        person_options = '<option value="">Inga personer registrerade</option>'

    msg_class = "ok" if msg_type == "ok" else "warn"
    msg_html = f'<div class="{msg_class}">{esc(msg)}</div>' if msg else ""
    
    active_info_html = ""
    if active_in_info:
        active_info_html = f'<div class="active-stamp">✅ Du är instämplad sedan {active_in_info}</div>'

    return f"""<!doctype html>
<html lang="sv">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Personalliggare – IN/UT</title>
  <link rel="stylesheet" href="/static/style.css">
  <script src="/static/i18n.js"></script>
  <style>
    body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;margin:0;background:#f6f8f7;}}
    header{{background:#217A4A;color:#fff;padding:16px 18px;}}
    h1{{margin:0;font-size:20px;}}
    .wrap{{max-width:700px;margin:0 auto;padding:16px;}}
    .box{{border:1px solid #ddd;border-radius:12px;padding:14px;margin:12px 0;background:#fff;}}
    label{{display:block;margin:10px 0 6px;font-weight:600;}}
    input,select{{width:100%;padding:12px;font-size:16px;border:1px solid #ccc;border-radius:10px;box-sizing:border-box;}}
    .row{{display:grid;grid-template-columns:1fr 1fr;gap:10px;}}
    .btn{{width:100%;padding:16px;border-radius:12px;border:0;font-size:18px;font-weight:700;cursor:pointer;}}
    .in{{background:#217A4A;color:#fff;}}
    .ut{{background:#c0392b;color:#fff;}}
    .muted{{color:#666;font-size:14px;}}
    .ok{{color:#217A4A;font-weight:700;padding:10px;background:#e9f7ef;border-radius:8px;margin-bottom:10px;}}
    .warn{{color:#c0392b;font-weight:700;padding:10px;background:#fdecea;border-radius:8px;margin-bottom:10px;}}
    .active-stamp{{color:#217A4A;font-weight:700;padding:12px;background:#e9f7ef;border-radius:8px;margin:10px 0;border:2px solid #217A4A;}}
    a{{color:#217A4A;text-decoration:none;font-weight:600;}}
    .linkbtn{{display:inline-block;padding:10px 12px;border:1px solid #ccc;border-radius:10px;margin-top:10px;background:#fff;margin-right:8px;}}
    table th{{text-align:left;}}
  </style>
  <script>
    function checkActiveStatus() {{
      var sel = document.getElementById('person_select');
      if (sel && sel.value) {{
        document.getElementById('stamp_form').action = '/kitchen/liggare/stamp?check=' + sel.value;
      }}
    }}
  </script>
</head>
<body>
<header>
  <h1>🧾 <span data-i18n="staff.title">Personalliggare</span></h1>
</header>

<div class="wrap">
  {msg_html}

  <div class="box">
    <div class="muted" data-i18n="staff.instructions">Välj person, skriv signatur, stämpla <b>IN</b> eller <b>UT</b>.</div>

    <form id="stamp_form" method="post" action="/kitchen/liggare/stamp">
      <label data-i18n="staff.select_person">Välj person *</label>
      <select name="pnr" id="person_select" required>
        {person_options}
      </select>
      
      {active_info_html}

      <label data-i18n="staff.signature">Signering * (ditt namn)</label>
      <input name="signature" required placeholder="Skriv ditt namn">

      <label data-i18n="staff.comment">Kommentar (valfritt)</label>
      <input name="comment" placeholder="t.ex. extra pass">

      <label>Pass</label>
      <select name="pass_id">
        <option value="Arbetspass" selected>Arbetspass (standard)</option>
        <option value="Morgon">Morgon</option>
        <option value="Förmiddag">Förmiddag</option>
        <option value="Eftermiddag">Eftermiddag</option>
        <option value="Kväll">Kväll</option>
        <option value="Extra">Extra</option>
      </select>

      <div style="margin-top:14px" class="row">
        <button class="btn in" name="action" value="IN" type="submit">✅ <span data-i18n="staff.clock_in">STÄMPLA IN</span></button>
        <button class="btn ut" name="action" value="UT" type="submit">⏹️ <span data-i18n="staff.clock_out">STÄMPLA UT</span></button>
      </div>
    </form>
  </div>

  <div class="box">
    <div style="font-weight:700;margin-bottom:10px;" data-i18n="staff.today_stamps">📋 Dagens stämplingar</div>
    {sessions_html}
  </div>

  <div class="box">
    <a class="linkbtn" href="/egenkontroll">⬅️ <span data-i18n="staff.back_kitchen">Tillbaka till Kök/iPad</span></a>
    <a class="linkbtn" href="/ledning/personalliggare">📊 <span data-i18n="staff.management_report">Ledning: rapport</span></a>
  </div>
</div>
</body>
</html>"""

@personalliggare_clock_bp.route("/kitchen/liggare", methods=["GET"])
def kitchen_liggare():
    msg = request.args.get("msg", "")
    msg_type = request.args.get("type", "ok")
    selected_pnr = request.args.get("pnr", "")
    return _html_page(msg=msg, msg_type=msg_type, selected_pnr=selected_pnr)

@personalliggare_clock_bp.route("/kitchen/liggare/stamp", methods=["POST"])
def kitchen_liggare_stamp():
    pnr = (request.form.get("pnr") or "").strip()
    signature = (request.form.get("signature") or "").strip()
    action = (request.form.get("action") or "").strip().upper()
    comment = (request.form.get("comment") or "").strip()
    pass_id = (request.form.get("pass_id") or "Arbetspass").strip()

    if action not in ("IN", "UT"):
        return redirect("/kitchen/liggare?msg=Fel: okänd action&type=warn")

    if not pnr:
        return redirect("/kitchen/liggare?msg=Fel: välj en person från listan&type=warn")
    
    if not signature:
        return redirect(f"/kitchen/liggare?msg=Fel: signering krävs&type=warn&pnr={pnr}")

    person = _get_person_by_pnr(pnr)
    if not person:
        return redirect("/kitchen/liggare?msg=Fel: personen finns inte i registret&type=warn")
    
    name = person.get("name", "")
    active_in = _get_active_in(pnr)

    if action == "IN":
        if active_in:
            return redirect(f"/kitchen/liggare?msg=Du är redan instämplad ({human_dt_sv(active_in.get('ts_iso',''))})&type=warn&pnr={pnr}")
    elif action == "UT":
        if not active_in:
            return redirect(f"/kitchen/liggare?msg=Ingen aktiv instämpling hittades för denna person&type=warn&pnr={pnr}")

    ts = _now_iso()
    event = {
        "ts_iso": ts,
        "date": _today_str(),
        "action": action,
        "name": name,
        "pnr": pnr,
        "pnr_masked": _mask_pnr(pnr),
        "signature": signature,
        "comment": comment,
        "pass_id": pass_id,
        "source": "kitchen_ipad",
    }
    _append_event(event)

    action_text = "IN-stämplad" if action == "IN" else "UT-stämplad (passet avslutat)"
    return redirect(f"/kitchen/liggare?msg=OK: {action_text} {human_dt_sv(ts)}&type=ok")


@personalliggare_clock_bp.route("/ledning/personal", methods=["GET", "POST"])
def ledning_personal():
    import time
    rows = _load_personal()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            name = (request.form.get("name") or "").strip()
            pnr  = (request.form.get("pnr") or "").strip()
            active = True if request.form.get("active") == "on" else False

            if name and pnr:
                rows.append({
                    "id": str(int(time.time() * 1000)),
                    "name": name,
                    "pnr": pnr,
                    "active": active
                })
                _save_personal(rows)

        elif action == "toggle":
            pid = request.form.get("id")
            for r in rows:
                if r.get("id") == pid:
                    r["active"] = not bool(r.get("active"))
                    break
            _save_personal(rows)

        elif action == "delete":
            pid = request.form.get("id")
            rows = [r for r in rows if r.get("id") != pid]
            _save_personal(rows)

        return redirect("/ledning/personal")

    def esc(s):
        return (s or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")

    rows_html = ""
    for r in rows:
        status = "✅ Aktiv" if r.get("active") else "⛔ Inaktiv"
        toggle_text = "Inaktivera" if r.get("active") else "Aktivera"
        rows_html += f'''
        <tr>
          <td style="padding:8px;">{esc(r.get("name",""))}</td>
          <td style="padding:8px;">{_mask_pnr(r.get("pnr",""))}</td>
          <td style="padding:8px;">{status}</td>
          <td style="padding:8px;white-space:nowrap;">
            <form method="post" style="display:inline;">
              <input type="hidden" name="action" value="toggle">
              <input type="hidden" name="id" value="{esc(r.get("id",""))}">
              <button type="submit" style="padding:6px 10px;border-radius:6px;border:1px solid #ccc;cursor:pointer;">{toggle_text}</button>
            </form>
            <form method="post" style="display:inline;margin-left:6px;">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="id" value="{esc(r.get("id",""))}">
              <button type="submit" onclick="return confirm('Ta bort person?')" style="padding:6px 10px;border-radius:6px;border:1px solid #ccc;cursor:pointer;">Ta bort</button>
            </form>
          </td>
        </tr>
        '''
    
    if not rows:
        rows_html = '<tr><td colspan="4" style="padding:8px;color:#666;">Inga personer registrerade ännu.</td></tr>'

    return f"""<!doctype html>
<html lang="sv">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Personlista – Ledning</title>
  <style>
    body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;margin:0;background:#f6f8f7;}}
    header{{background:#217A4A;color:#fff;padding:16px 18px;}}
    h1{{margin:0;font-size:20px;}}
    .wrap{{max-width:900px;margin:0 auto;padding:16px;}}
    .box{{border:1px solid #ddd;border-radius:12px;padding:14px;margin:12px 0;background:#fff;}}
    label{{display:block;margin:10px 0 6px;font-weight:600;}}
    input[type=text]{{width:100%;padding:10px;font-size:16px;border:1px solid #ccc;border-radius:8px;box-sizing:border-box;}}
    .btn{{padding:12px 20px;border-radius:10px;border:0;font-size:16px;font-weight:700;cursor:pointer;background:#217A4A;color:#fff;}}
    a{{color:#217A4A;text-decoration:none;font-weight:600;}}
    table{{width:100%;border-collapse:collapse;}}
    th{{background:#217A4A;color:#fff;padding:10px;text-align:left;}}
    td{{border-bottom:1px solid #ddd;}}
  </style>
</head>
<body>
<header>
  <h1>👥 Personlista (Ledning)</h1>
</header>

<div class="wrap">
  <div class="box">
    <p style="margin:0 0 10px;color:#666;">Lägg till personer som ska kunna stämpla. Inaktiva syns inte i köksrullistan.</p>
    <h3 style="margin:0 0 10px;">Lägg till person</h3>
    <form method="post">
      <input type="hidden" name="action" value="add">
      <label>Namn *</label>
      <input type="text" name="name" required placeholder="Förnamn Efternamn">
      <label>Personnummer *</label>
      <input type="text" name="pnr" required placeholder="ÅÅÅÅMMDD-XXXX">
      <label style="display:flex;align-items:center;gap:8px;margin-top:10px;">
        <input type="checkbox" name="active" checked style="width:auto;"> Aktiv
      </label>
      <button class="btn" type="submit" style="margin-top:14px;">Spara</button>
    </form>
  </div>
  
  <div class="box" style="overflow-x:auto;">
    <h3 style="margin:0 0 10px;">Befintliga</h3>
    <table>
      <tr><th>Namn</th><th>Personnummer</th><th>Status</th><th>Åtgärder</th></tr>
      {rows_html}
    </table>
  </div>
  
  <div class="box">
    <a href="/">⬅️ Tillbaka till dashboard</a>
  </div>
</div>
</body>
</html>"""


@personalliggare_clock_bp.route("/ledning/personalliggare", methods=["GET"])
def ledning_personalliggare():
    if session.get("role") != "admin":
        return redirect("/ledning/login?next=/ledning/personalliggare")

    from_date = request.args.get("from", _today_str())
    to_date = request.args.get("to", _today_str())
    filter_pnr = request.args.get("pnr", "").strip()

    all_events = _read_all_events()
    filtered = [e for e in all_events if from_date <= e.get("date", "")[:10] <= to_date]
    if filter_pnr:
        filtered = [e for e in filtered if filter_pnr in e.get("pnr", "")]

    filtered.sort(key=lambda x: x.get("ts_iso", ""))

    sessions_by_pnr = {}
    for e in filtered:
        pnr = e.get("pnr", "")
        if pnr not in sessions_by_pnr:
            sessions_by_pnr[pnr] = {"name": e.get("name", ""), "pnr": pnr, "ins": [], "outs": []}
        if e.get("action") == "IN":
            sessions_by_pnr[pnr]["ins"].append(e)
            sessions_by_pnr[pnr]["name"] = e.get("name", "") or sessions_by_pnr[pnr]["name"]
        elif e.get("action") == "UT":
            sessions_by_pnr[pnr]["outs"].append(e)

    passes = []
    total_minutes = 0
    hours_by_person = {}
    hours_by_pass = {}
    for pnr, data in sessions_by_pnr.items():
        ins = data["ins"]
        outs = data["outs"]
        for i, in_event in enumerate(ins):
            out_event = outs[i] if i < len(outs) else None
            in_ts = in_event.get("ts_iso", "")
            out_ts = out_event.get("ts_iso", "") if out_event else ""
            pass_id = in_event.get("pass_id", "Arbetspass")
            worked_min = 0
            if in_ts and out_ts:
                try:
                    dt_in = datetime.fromisoformat(in_ts)
                    dt_out = datetime.fromisoformat(out_ts)
                    worked_min = int((dt_out - dt_in).total_seconds() / 60)
                    total_minutes += worked_min
                    hours_by_person[pnr] = hours_by_person.get(pnr, 0) + worked_min
                    hours_by_pass[pass_id] = hours_by_pass.get(pass_id, 0) + worked_min
                except:
                    pass
            passes.append({
                "date": in_event.get("date", ""),
                "name": data["name"],
                "pnr": pnr,
                "pass_id": pass_id,
                "in_time": human_dt_sv(in_ts),
                "out_time": human_dt_sv(out_ts) if out_ts else "–",
                "worked_min": worked_min,
                "worked_str": f"{worked_min // 60}h {worked_min % 60}m" if worked_min else "–",
                "sign_in": in_event.get("signature", ""),
                "sign_out": out_event.get("signature", "") if out_event else "",
                "comment": in_event.get("comment", "")
            })

    total_hours = total_minutes // 60
    total_mins_rem = total_minutes % 60

    summary_by_person_html = ""
    if hours_by_person:
        summary_by_person_html = "<h3 style='margin:0 0 10px;'>Timmar per person</h3><table style='width:100%;border-collapse:collapse;font-size:14px;'><tr style='background:#f0f0f0;'><th style='padding:8px;text-align:left;'>Personnummer</th><th>Timmar</th></tr>"
        for pnr, mins in sorted(hours_by_person.items()):
            hrs = mins // 60
            rem = mins % 60
            summary_by_person_html += f"<tr style='border-bottom:1px solid #ddd;'><td style='padding:8px;'>{pnr}</td><td style='padding:8px;'>{hrs}h {rem}m</td></tr>"
        summary_by_person_html += "</table>"

    summary_by_pass_html = ""
    if hours_by_pass:
        summary_by_pass_html = "<h3 style='margin:0 0 10px;'>Timmar per pass</h3><table style='width:100%;border-collapse:collapse;font-size:14px;'><tr style='background:#f0f0f0;'><th style='padding:8px;text-align:left;'>Pass</th><th>Timmar</th></tr>"
        for pass_id, mins in sorted(hours_by_pass.items()):
            hrs = mins // 60
            rem = mins % 60
            summary_by_pass_html += f"<tr style='border-bottom:1px solid #ddd;'><td style='padding:8px;'>{pass_id}</td><td style='padding:8px;'>{hrs}h {rem}m</td></tr>"
        summary_by_pass_html += "</table>"

    passes_html = ""
    if passes:
        passes_html = """
        <table style="width:100%;border-collapse:collapse;font-size:14px;">
            <tr style="background:#217A4A;color:#fff;"><th style="padding:8px;">Datum</th><th>Namn</th><th>Personnummer</th><th>Pass</th><th>IN</th><th>UT</th><th>Tid</th><th>Sign IN</th><th>Sign UT</th></tr>
        """
        for p in passes:
            passes_html += f"""
            <tr style="border-bottom:1px solid #ddd;">
                <td style="padding:8px;">{p['date']}</td>
                <td style="padding:8px;">{p['name']}</td>
                <td style="padding:8px;">{p['pnr']}</td>
                <td style="padding:8px;">{p['pass_id']}</td>
                <td style="padding:8px;">{p['in_time']}</td>
                <td style="padding:8px;">{p['out_time']}</td>
                <td style="padding:8px;">{p['worked_str']}</td>
                <td style="padding:8px;">{p['sign_in']}</td>
                <td style="padding:8px;">{p['sign_out']}</td>
            </tr>
            """
        passes_html += "</table>"
    else:
        passes_html = "<div style='color:#666;'>Inga pass hittades för vald period.</div>"

    return f"""<!doctype html>
<html lang="sv">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Personalliggare – Ledning</title>
  <style>
    body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;margin:0;background:#f6f8f7;}}
    header{{background:#217A4A;color:#fff;padding:16px 18px;}}
    h1{{margin:0;font-size:20px;}}
    .wrap{{max-width:1000px;margin:0 auto;padding:16px;}}
    .box{{border:1px solid #ddd;border-radius:12px;padding:14px;margin:12px 0;background:#fff;}}
    label{{font-weight:600;margin-right:8px;}}
    input[type=date],input[type=text]{{padding:8px;border:1px solid #ccc;border-radius:6px;}}
    .btn{{padding:10px 16px;border-radius:8px;border:0;font-weight:700;cursor:pointer;}}
    .btn-primary{{background:#217A4A;color:#fff;}}
    .btn-secondary{{background:#eee;color:#333;}}
    a{{color:#217A4A;text-decoration:none;font-weight:600;}}
    .stats{{font-size:18px;font-weight:700;color:#217A4A;margin:10px 0;}}
    table th{{text-align:left;}}
  </style>
</head>
<body>
<header>
  <h1>🧾 Personalliggare – Ledning</h1>
</header>

<div class="wrap">
  <div class="box">
    <form method="get" style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;">
      <label>Från:</label>
      <input type="date" name="from" value="{from_date}">
      <label>Till:</label>
      <input type="date" name="to" value="{to_date}">
      <label>Personnummer:</label>
      <input type="text" name="pnr" value="{filter_pnr}" placeholder="Filtrera (valfritt)">
      <button class="btn btn-primary" type="submit">Filtrera</button>
      <a href="/ledning/personalliggare/csv?from={from_date}&to={to_date}&pnr={filter_pnr}" class="btn btn-secondary">📥 Exportera CSV</a>
    </form>
  </div>

  <div class="box">
    <div class="stats">Total arbetad tid: {total_hours}h {total_mins_rem}m</div>
  </div>

  <div class="box" style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
    <div>{summary_by_person_html}</div>
    <div>{summary_by_pass_html}</div>
  </div>

  <div class="box" style="overflow-x:auto;">
    {passes_html}
  </div>

  <div class="box">
    <a href="/ledning">← Tillbaka till Ledning</a>
  </div>
</div>
</body>
</html>"""


@personalliggare_clock_bp.route("/ledning/personalliggare/csv", methods=["GET"])
def ledning_personalliggare_csv():
    if session.get("role") != "admin":
        return redirect("/ledning/login?next=/ledning/personalliggare")

    from_date = request.args.get("from", _today_str())
    to_date = request.args.get("to", _today_str())
    filter_pnr = request.args.get("pnr", "").strip()

    all_events = _read_all_events()
    filtered = [e for e in all_events if from_date <= e.get("date", "")[:10] <= to_date]
    if filter_pnr:
        filtered = [e for e in filtered if filter_pnr in e.get("pnr", "")]

    filtered.sort(key=lambda x: x.get("ts_iso", ""))

    sessions_by_pnr = {}
    for e in filtered:
        pnr = e.get("pnr", "")
        if pnr not in sessions_by_pnr:
            sessions_by_pnr[pnr] = {"name": e.get("name", ""), "pnr": pnr, "ins": [], "outs": []}
        if e.get("action") == "IN":
            sessions_by_pnr[pnr]["ins"].append(e)
            sessions_by_pnr[pnr]["name"] = e.get("name", "") or sessions_by_pnr[pnr]["name"]
        elif e.get("action") == "UT":
            sessions_by_pnr[pnr]["outs"].append(e)

    output = StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["personnummer", "namn", "datum", "pass", "in_tid", "ut_tid", "arbetade_minuter", "arbetade_timmar", "sign_in", "sign_out", "kommentar"])

    for pnr, data in sessions_by_pnr.items():
        ins = data["ins"]
        outs = data["outs"]
        for i, in_event in enumerate(ins):
            out_event = outs[i] if i < len(outs) else None
            in_ts = in_event.get("ts_iso", "")
            out_ts = out_event.get("ts_iso", "") if out_event else ""
            pass_id = in_event.get("pass_id", "Arbetspass")
            date_str = in_event.get("date", "")
            worked_min = 0
            if in_ts and out_ts:
                try:
                    dt_in = datetime.fromisoformat(in_ts)
                    dt_out = datetime.fromisoformat(out_ts)
                    worked_min = int((dt_out - dt_in).total_seconds() / 60)
                except:
                    pass
            worked_hours = round(worked_min / 60, 2)
            writer.writerow([
                pnr,
                data["name"],
                date_str,
                pass_id,
                in_ts,
                out_ts,
                worked_min,
                worked_hours,
                in_event.get("signature", ""),
                out_event.get("signature", "") if out_event else "",
                in_event.get("comment", "")
            ])

    csv_content = output.getvalue()
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=personalliggare_{from_date}_{to_date}.csv"}
    )
