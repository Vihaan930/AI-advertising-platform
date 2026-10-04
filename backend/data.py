"""Data-access layer: CSV / JSON / MySQL -> one normalized schema. Datasets are read-only SIMULATED data.
Campaign changes never touch datasets; they go to an overlay in app_state.json (application state)."""
import csv, json, logging, os, re
from pathlib import Path

log = logging.getLogger("data")
ROOT = Path(__file__).parent.parent
DATA = Path(os.getenv("DATA_DIR", ROOT / "data"))
STATE = Path(os.getenv("STATE_FILE", ROOT / "app_state.json"))
FILES = {"json": "intelligent_ad_management_dataset.json", "json_flat": "intelligent_ad_management_social_style.json",
         "csv": "Social_Media_Advertising.csv"}
SOURCES = ["json", "json_flat", "csv", "mysql"]
PLATFORM = {"google search": "google_ads", "google shopping": "google_ads", "youtube": "google_ads",
            "facebook": "meta_ads", "instagram": "meta_ads"}
_cache = {}

class DataError(Exception): pass

# ---- application state (settings + campaign-change overlay) ----
def _default(): return {"settings": {"language": "en", "source": "json"}, "overrides": {}, "created": []}
def state():
    try: return json.loads(STATE.read_text("utf-8"))
    except FileNotFoundError: return _default()
    except ValueError: log.error("app_state.json is corrupt; using defaults"); return _default()
def save(s): STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False), "utf-8")
def source(): return state()["settings"]["source"]
def ready(src): return bool(os.getenv("MYSQL_USER")) if src == "mysql" else (DATA / FILES[src]).exists()

# ---- normalizers -> campaign_id, campaign_name, platform, date, budget, spend, impressions, clicks, conversions, revenue, status, currency
def _flat(r, cur):
    c = {k.lower(): v for k, v in r.items()}
    spend = float(str(c["acquisition_cost"]).replace("$", "").replace(",", ""))
    days = int(re.sub(r"\D", "", c["duration"]) or 1); clicks = int(c["clicks"])
    return dict(campaign_id=int(c["campaign_id"]), campaign_name=f'{c["company"]} - {c["campaign_goal"]} ({c["channel_used"]})',
                platform=PLATFORM.get(c["channel_used"].lower(), "other"), date=c["date"], budget=round(spend / days, 2),
                spend=spend, impressions=int(c["impressions"]), clicks=clicks,
                conversions=round(clicks * float(c["conversion_rate"]), 2),  # derived: clicks x conversion rate
                revenue=round(spend * float(c["roi"]), 2),                   # derived: acquisition cost x ROI
                status="active", currency=cur)

def _relational(t):
    acc = {a["ad_account_id"]: a for a in t["ad_accounts"]}; camp = {c["campaign_id"]: c for c in t["campaigns"]}
    out = []
    for m in t["daily_campaign_metrics"]:
        c = camp[m["campaign_id"]]; a = acc[c["ad_account_id"]]
        out.append(dict(campaign_id=c["campaign_id"], campaign_name=c["campaign_name"], platform=a["platform"],
                        date=str(m["metric_date"]), budget=float(c["daily_budget"]), spend=float(m["spend"]),
                        impressions=int(m["impressions"]), clicks=int(m["clicks"]), conversions=float(m["conversions"]),
                        revenue=float(m["conversion_value"]), status=c["status"], currency=a["currency_code"]))
    return out

def _each(fn, rows, *a):
    out = []
    for r in rows:
        try: out.append(fn(r, *a))
        except (KeyError, ValueError, TypeError): log.warning("skipped malformed row")
    return out

def _mysql():
    import mysql.connector
    cn = mysql.connector.connect(host=os.getenv("MYSQL_HOST", "localhost"), port=int(os.getenv("MYSQL_PORT", 3306)),
        user=os.getenv("MYSQL_USER"), password=os.getenv("MYSQL_PASSWORD"), database=os.getenv("MYSQL_DB", "intelligent_ad_management"))
    cur = cn.cursor(dictionary=True); t = {}
    for n in ("ad_accounts", "campaigns", "daily_campaign_metrics"):
        cur.execute(f"SELECT * FROM {n}"); t[n] = cur.fetchall()
    cn.close(); return _relational(t)

def load(src):
    if src in _cache: return _cache[src]
    try:
        if src == "mysql": rs = _mysql()
        elif src == "json": rs = _relational(json.loads((DATA / FILES[src]).read_text("utf-8")))
        elif src == "json_flat": rs = _each(_flat, json.loads((DATA / FILES[src]).read_text("utf-8"))["records"], "INR")
        elif src == "csv":
            with open(DATA / FILES[src], newline="", encoding="utf-8") as f: rs = _each(_flat, csv.DictReader(f), "USD")
        else: raise DataError(f"unknown source '{src}'")
    except DataError: raise
    except Exception as e: raise DataError(f"source '{src}' unavailable: {e}") from e
    if not rs: raise DataError(f"source '{src}' produced no valid rows")
    _cache[src] = rs; return rs

# ---- queries (overlay applied here) ----
def rows(src=None, platform=None, status=None, date_from=None, date_to=None, ids=None):
    src = src or source(); s = state(); ov = s["overrides"]; out = []
    for r in load(src) + [x for x in s["created"] if x["source"] == src]:
        o = ov.get(f"{src}:{r['campaign_id']}")
        if o: r = {**r, **o}
        if (platform and r["platform"] != platform) or (status and r["status"] != status) or (ids and r["campaign_id"] not in ids) \
           or (date_from and r["date"] < date_from) or (date_to and r["date"] > date_to): continue
        out.append(r)
    return out

def metrics(rs):
    sp, im, cl, cv, rv = (sum(r[k] for r in rs) for k in ("spend", "impressions", "clicks", "conversions", "revenue"))
    q = lambda a, b, n=1: round(a / b * n, 2) if b else None
    return {"spend": round(sp, 2), "impressions": im, "clicks": cl, "conversions": round(cv, 2), "revenue": round(rv, 2),
            "ctr": q(cl, im, 100), "cpc": q(sp, cl), "cpa": q(sp, cv), "roas": q(rv, sp), "conversion_rate": q(cv, cl, 100)}

def by_campaign(rs):
    g = {}
    for r in rs: g.setdefault(r["campaign_id"], []).append(r)
    return [{"campaign_id": i, "campaign_name": x[-1]["campaign_name"], "platform": x[-1]["platform"], "status": x[-1]["status"],
             "daily_budget": x[-1]["budget"], "currency": x[-1]["currency"], **metrics(x)} for i, x in g.items()]
