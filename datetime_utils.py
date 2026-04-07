from datetime import datetime

_SV_MONTHS = ["jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]

def human_dt_sv(iso_str: str) -> str:
    """
    Tar t.ex. '2026-01-05T09:57:27' (eller med 'Z') och returnerar:
    '5 jan 2026 kl. 09:57'
    """
    if not iso_str:
        return ""

    s = str(iso_str).strip()

    if s.endswith("Z"):
        s = s[:-1]

    try:
        dt = datetime.fromisoformat(s)
    except Exception:
        return str(iso_str)

    day = dt.day
    month = _SV_MONTHS[dt.month - 1]
    year = dt.year
    hhmm = dt.strftime("%H:%M")
    return f"{day} {month} {year} kl. {hhmm}"

def register_template_filters(app):
    @app.template_filter("human_dt")
    def _human_dt_filter(value):
        return human_dt_sv(value)
