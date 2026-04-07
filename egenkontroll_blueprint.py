from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from datetime import datetime, date
import os, json

egenkontroll_bp = Blueprint("egenkontroll", __name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PASSES_PATH = os.path.join(DATA_DIR, "passes.json")
LOG_PATH = os.path.join(DATA_DIR, "egenkontroll_log.jsonl")

def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)

def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        return default

def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def _append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def _get_passes():
    _ensure_data_dir()
    passes = _read_json(PASSES_PATH, {"passes": ["Morgon", "Förmiddag", "Eftermiddag", "Kväll"]})
    if not isinstance(passes, dict) or "passes" not in passes or not isinstance(passes["passes"], list):
        passes = {"passes": ["Morgon", "Förmiddag", "Eftermiddag", "Kväll"]}
    passes["passes"] = [p.strip() for p in passes["passes"] if str(p).strip()]
    if not passes["passes"]:
        passes["passes"] = ["Morgon", "Förmiddag", "Eftermiddag", "Kväll"]
    return passes["passes"]

def _load_logs():
    _ensure_data_dir()
    rows = []
    if not os.path.exists(LOG_PATH):
        return rows
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows

def _today_str():
    return date.today().isoformat()

def _is_admin():
    return session.get("role") == "admin"

def _require_admin():
    if not _is_admin():
        flash("Endast ledning (du/Daniel) har tillgång till detta.", "error")
        return False
    return True

@egenkontroll_bp.route("/kitchen", methods=["GET"])
def kitchen_home():
    session["role"] = "kitchen"
    return redirect(url_for("egenkontroll.egenkontroll_form"))

@egenkontroll_bp.route("/ledning", methods=["GET", "POST"])
def admin_login():
    required_pin = os.environ.get("ADMIN_PIN", "").strip()
    if request.method == "POST":
        pin = (request.form.get("pin") or "").strip()
        if not required_pin or pin == required_pin:
            session["role"] = "admin"
            return redirect(url_for("egenkontroll.egenkontroll_report"))
        flash("Fel PIN.", "error")
    return render_template("admin_login.html", required_pin=bool(required_pin))

@egenkontroll_bp.route("/egenkontroll", methods=["GET"])
def egenkontroll_form():
    passes = _get_passes()
    logs = _load_logs()
    today = _today_str()

    done = set()
    for r in logs:
        if r.get("date") == today:
            done.add(r.get("pass"))

    return render_template(
        "egenkontroll.html",
        today=today,
        passes=passes,
        done=sorted(done)
    )

@egenkontroll_bp.route("/egenkontroll/submit", methods=["POST"])
def egenkontroll_submit():
    passes = _get_passes()
    today = _today_str()

    pass_name = (request.form.get("pass_name") or "").strip()
    signer = (request.form.get("signer") or "").strip()
    comment = (request.form.get("comment") or "").strip()

    kyl_ok = (request.form.get("kyl_ok") or "ok").strip()
    frys_ok = (request.form.get("frys_ok") or "ok").strip()
    kyl_temp = (request.form.get("kyl_temp") or "").strip()
    frys_temp = (request.form.get("frys_temp") or "").strip()

    stad_ok = (request.form.get("stad_ok") or "ja").strip()
    hygien_ok = (request.form.get("hygien_ok") or "ja").strip()

    if pass_name not in passes:
        flash("Välj ett giltigt pass.", "error")
        return redirect(url_for("egenkontroll.egenkontroll_form"))

    if not signer:
        flash("Välj/ange namn för signering.", "error")
        return redirect(url_for("egenkontroll.egenkontroll_form"))

    logs = _load_logs()
    for r in logs:
        if r.get("date") == today and r.get("pass") == pass_name:
            flash(f"Passet '{pass_name}' är redan ifyllt idag och kan inte skrivas över.", "error")
            return redirect(url_for("egenkontroll.egenkontroll_form"))

    payload = {
        "ts": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "date": today,
        "pass": pass_name,
        "signer": signer,
        "kyl_ok": kyl_ok,
        "frys_ok": frys_ok,
        "kyl_temp": kyl_temp,
        "frys_temp": frys_temp,
        "stad_ok": stad_ok,
        "hygien_ok": hygien_ok,
        "comment": comment
    }
    _append_jsonl(LOG_PATH, payload)
    flash("Egenkontroll sparad och signerad.", "success")
    return redirect(url_for("egenkontroll.egenkontroll_form"))

@egenkontroll_bp.route("/egenkontroll/rapport", methods=["GET"])
def egenkontroll_report():
    if not _require_admin():
        return redirect(url_for("egenkontroll.egenkontroll_form"))

    passes = _get_passes()
    logs = _load_logs()

    by_date = {}
    for r in logs:
        d = r.get("date")
        if not d:
            continue
        by_date.setdefault(d, []).append(r)

    dates = sorted(by_date.keys(), reverse=True)

    summary = []
    for d in dates:
        done = set([x.get("pass") for x in by_date[d] if x.get("pass")])
        missing = [p for p in passes if p not in done]
        summary.append({
            "date": d,
            "done": sorted(done),
            "missing": missing,
            "is_complete": (len(missing) == 0),
            "rows": sorted(by_date[d], key=lambda x: x.get("pass") or "")
        })

    return render_template("egenkontroll_rapport.html", passes=passes, summary=summary)

@egenkontroll_bp.route("/egenkontroll/passes", methods=["GET", "POST"])
def egenkontroll_passes():
    if not _require_admin():
        return redirect(url_for("egenkontroll.egenkontroll_form"))

    passes = _get_passes()

    if request.method == "POST":
        action = (request.form.get("action") or "").strip()
        name = (request.form.get("name") or "").strip()

        if action == "add" and name:
            if name not in passes:
                passes.append(name)
        elif action == "remove" and name:
            passes = [p for p in passes if p != name]

        _ensure_data_dir()
        _write_json(PASSES_PATH, {"passes": passes})
        flash("Passlistan uppdaterad.", "success")
        return redirect(url_for("egenkontroll.egenkontroll_passes"))

    return render_template("passes_admin.html", passes=passes)
