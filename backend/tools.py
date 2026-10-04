"""MCP tools. Read-only tools execute directly. Tools with mutating=True only PREVIEW; they run after human confirmation."""
import json, logging, time, uuid
from datetime import date
from . import data as D

log = logging.getLogger("tools")
class ToolError(Exception): pass
TOOLS, PENDING = {}, {}
F = {"date_from": ("string", "YYYY-MM-DD", 0), "date_to": ("string", "YYYY-MM-DD", 0),
     "platform": ("string", "google_ads | meta_ads", 0), "status": ("string", "active|paused|completed|draft", 0)}
CID = {"campaign_id": ("integer", "Campaign ID (resolve names with search_campaigns first)", 1)}
SORT = {"spend", "roas", "ctr", "cpc", "cpa", "conversions", "clicks", "revenue", "impressions"}

def tool(desc, mutating=False, **p):
    def w(fn):
        props = {k: {"type": v[0], "description": v[1], **({"items": {"type": "integer"}} if v[0] == "array" else {})} for k, v in p.items()}
        TOOLS[fn.__name__] = {"fn": fn, "description": desc, "mutating": mutating,
                              "inputSchema": {"type": "object", "properties": props, "required": [k for k, v in p.items() if v[2]]}}
        return fn
    return w

def _one(cid):
    c = D.by_campaign(D.rows(ids={cid}))
    if not c: raise ToolError(f"campaign {cid} not found in source '{D.source()}'")
    return c[0]
def _rank(cs, key, order="desc", limit=20):
    if key not in SORT: raise ToolError(f"sort_by must be one of {sorted(SORT)}")
    return sorted([c for c in cs if c.get(key) is not None], key=lambda c: c[key], reverse=order == "desc")[:int(limit)]

# ---------------- read-only tools ----------------
@tool("List campaigns with aggregated metrics, sorted.", sort_by=("string", "|".join(sorted(SORT)), 0), order=("string", "asc|desc", 0), limit=("integer", "default 20", 0), **F)
def list_campaigns(platform=None, status=None, date_from=None, date_to=None, sort_by="spend", order="desc", limit=20):
    cs = D.by_campaign(D.rows(platform=platform, status=status, date_from=date_from, date_to=date_to))
    return {"total_matching": len(cs), "campaigns": _rank(cs, sort_by, order, limit)}

@tool("Get one campaign with all-time metrics.", **CID)
def get_campaign(campaign_id): return _one(campaign_id)

@tool("Find campaigns by words in the name.", query=("string", "words in campaign name", 1))
def search_campaigns(query):
    w = query.lower().split()
    return D.by_campaign([r for r in D.rows() if all(x in r["campaign_name"].lower() for x in w)])[:10]

@tool("Metrics (spend, CTR, CPC, CPA, ROAS...) for one campaign and optional date range.", **CID, **{k: F[k] for k in ("date_from", "date_to")})
def get_campaign_metrics(campaign_id, date_from=None, date_to=None):
    c = _one(campaign_id); return {"campaign": c["campaign_name"], **D.metrics(D.rows(ids={campaign_id}, date_from=date_from, date_to=date_to))}

@tool("Compare several campaigns side by side.", campaign_ids=("array", "campaign IDs", 1))
def compare_campaigns(campaign_ids): return [_one(i) for i in campaign_ids]

@tool("Totals per platform (google_ads / meta_ads).", **{k: F[k] for k in ("date_from", "date_to")})
def get_platform_summary(date_from=None, date_to=None):
    g = {}
    for r in D.rows(date_from=date_from, date_to=date_to): g.setdefault(r["platform"], []).append(r)
    return {p: D.metrics(x) | {"campaigns": len({r["campaign_id"] for r in x})} for p, x in g.items()}

@tool("Daily performance trend of one campaign.", **CID, **{k: F[k] for k in ("date_from", "date_to")})
def get_campaign_performance(campaign_id, date_from=None, date_to=None):
    t = {}
    for r in D.rows(ids={campaign_id}, date_from=date_from, date_to=date_to): t.setdefault(r["date"], []).append(r)
    return {"campaign": _one(campaign_id)["campaign_name"], "daily": [{"date": d, **D.metrics(x)} for d, x in sorted(t.items())][-60:]}

def _mk(m):
    def f(campaign_id=None, platform=None, date_from=None, date_to=None):
        rs = D.rows(platform=platform, ids={campaign_id} if campaign_id else None, date_from=date_from, date_to=date_to)
        return {m: D.metrics(rs)[m], "scope": {"campaign_id": campaign_id, "platform": platform}, "rows_used": len(rs)}
    f.__name__ = f"calculate_{m}"
    tool(f"Backend-calculated {m.upper()} for a campaign, a platform, or everything.", campaign_id=("integer", "optional", 0), **{k: F[k] for k in ("platform", "date_from", "date_to")})(f)
for _m in ("roas", "ctr", "cpc", "cpa"): _mk(_m)

@tool("Campaigns with ROAS below threshold or spend without conversions.", roas_threshold=("number", "default 2.0", 0), **{k: F[k] for k in ("platform", "date_from", "date_to")})
def identify_underperforming_campaigns(roas_threshold=2.0, platform=None, date_from=None, date_to=None):
    out = []
    for c in D.by_campaign(D.rows(platform=platform, date_from=date_from, date_to=date_to)):
        if c["spend"] > 0 and c["conversions"] == 0: out.append({**c, "reason": "spend_without_conversions"})
        elif c["roas"] is not None and c["roas"] < roas_threshold: out.append({**c, "reason": f"roas_below_{roas_threshold}"})
    out.sort(key=lambda c: c["roas"] if c["roas"] is not None else -1)
    return {"threshold": roas_threshold, "total": len(out), "campaigns": out[:25]}

@tool("Campaigns with ROAS at or above threshold.", roas_threshold=("number", "default 4.0", 0), **{k: F[k] for k in ("platform", "date_from", "date_to")})
def identify_high_performing_campaigns(roas_threshold=4.0, platform=None, date_from=None, date_to=None):
    cs = [c for c in D.by_campaign(D.rows(platform=platform, date_from=date_from, date_to=date_to)) if (c["roas"] or 0) >= roas_threshold]
    return {"threshold": roas_threshold, "total": len(cs), "campaigns": _rank(cs, "roas", "desc", 25)}

@tool("WHAT-IF estimate of a budget change. Simple elasticity model, NOT a validated prediction.", **CID,
      change_pct=("number", "+20 = raise 20%, -15 = cut 15%", 1), elasticity=("number", "share of the spend change that carries into conversions; default 0.7", 0))
def simulate_budget_change(campaign_id, change_pct, elasticity=0.7):
    c = _one(campaign_id); k = 1 + change_pct / 100; g = 1 + (k - 1) * elasticity
    sp, rev = c["spend"] * k, c["revenue"] * g; tot = D.metrics(D.rows())["spend"]
    return {"label": "SIMULATION - estimate under stated assumptions, not a forecast",
            "assumption": f"conversions/revenue move by spend change x {elasticity}; revenue per conversion constant",
            "current": {"daily_budget": c["daily_budget"], "spend": c["spend"], "conversions": c["conversions"], "revenue": c["revenue"], "roas": c["roas"]},
            "estimated": {"daily_budget": round(c["daily_budget"] * k, 2), "spend": round(sp, 2), "conversions": round(c["conversions"] * g, 2),
                          "revenue": round(rev, 2), "roas": round(rev / sp, 2) if sp else None},
            "portfolio_spend": {"before": tot, "after": round(tot + c["spend"] * (k - 1), 2)}}

# ---------------- mutating tools: return (preview, operation); never execute directly ----------------
def _ov(cid, **patch): return ("override", f"{D.source()}:{cid}", patch)

@tool("Pause a campaign. MODIFIES DATA: needs user confirmation.", True, **CID)
def pause_campaign(campaign_id):
    c = _one(campaign_id)
    if c["status"] == "paused": raise ToolError("campaign is already paused")
    return {"campaign": c["campaign_name"], "status": f"{c['status']} -> paused"}, _ov(campaign_id, status="paused")

@tool("Resume a paused/draft campaign. MODIFIES DATA: needs user confirmation.", True, **CID)
def resume_campaign(campaign_id):
    c = _one(campaign_id)
    if c["status"] not in ("paused", "draft"): raise ToolError(f"cannot resume a campaign that is {c['status']}")
    return {"campaign": c["campaign_name"], "status": f"{c['status']} -> active"}, _ov(campaign_id, status="active")

@tool("Change daily budget by percentage OR to a new amount. MODIFIES DATA: needs user confirmation.", True, **CID,
      change_pct=("number", "e.g. 30 for +30%", 0), new_budget=("number", "absolute daily budget", 0))
def update_campaign_budget(campaign_id, change_pct=None, new_budget=None):
    c = _one(campaign_id)
    if (change_pct is None) == (new_budget is None): raise ToolError("provide exactly one of change_pct or new_budget")
    nb = round(c["daily_budget"] * (1 + change_pct / 100), 2) if change_pct is not None else round(float(new_budget), 2)
    if nb <= 0: raise ToolError("budget must be positive")
    return {"campaign": c["campaign_name"], "daily_budget": f"{c['daily_budget']} -> {nb} {c['currency']}"}, _ov(campaign_id, budget=nb)

@tool("Rename a campaign. MODIFIES DATA: needs user confirmation.", True, **CID, campaign_name=("string", "new name", 1))
def update_campaign(campaign_id, campaign_name):
    c = _one(campaign_id)
    return {"campaign": c["campaign_name"], "name": f"{c['campaign_name']} -> {campaign_name}"}, _ov(campaign_id, campaign_name=campaign_name)

@tool("Create a campaign (draft). MODIFIES DATA: needs user confirmation.", True, campaign_name=("string", "name", 1),
      platform=("string", "google_ads | meta_ads", 1), daily_budget=("number", "daily budget", 1), objective=("string", "awareness|traffic|leads|sales", 0))
def create_campaign(campaign_name, platform, daily_budget, objective="sales"):
    if platform not in ("google_ads", "meta_ads"): raise ToolError("platform must be google_ads or meta_ads")
    row = dict(campaign_id=900001 + len(D.state()["created"]), campaign_name=campaign_name, platform=platform, date=str(date.today()),
               budget=float(daily_budget), spend=0.0, impressions=0, clicks=0, conversions=0.0, revenue=0.0, status="draft",
               currency="USD" if D.source() == "csv" else "INR", source=D.source(), objective=objective)
    return {"new_campaign": campaign_name, "platform": platform, "daily_budget": row["budget"], "status": "draft"}, ("create", row)

# ---------------- execution + MCP JSON-RPC ----------------
def call(name, args):
    t = TOOLS.get(name)
    if not t: raise ToolError(f"unknown tool '{name}'")
    log.info("tool=%s args=%s", name, json.dumps(args, default=str)[:300])
    out = t["fn"](**args)
    if not t["mutating"]: return out
    preview, op = out; tok = uuid.uuid4().hex[:12]
    PENDING[tok] = {"tool": name, "args": args, "op": op, "preview": preview, "ts": time.time()}
    return {"requires_confirmation": True, "token": tok, "tool": name, "preview": preview,
            "note": "NOT executed. The user must press Confirm in the UI."}

def confirm(token, approve=True):
    p = PENDING.pop(token, None)
    if not p or time.time() - p["ts"] > 600: raise ToolError("confirmation expired or unknown")
    if not approve: log.info("CANCELLED %s", p["tool"]); return {"executed": False}
    op, s = p["op"], D.state()
    if op[0] == "override": s["overrides"].setdefault(op[1], {}).update(op[2])
    else: s["created"].append(op[1])
    D.save(s); log.info("EXECUTED %s %s", p["tool"], p["args"])
    return {"executed": True, "tool": p["tool"], "preview": p["preview"]}

def rpc(req):
    """Minimal MCP-compatible JSON-RPC: initialize, tools/list, tools/call."""
    m, p, i = req.get("method"), req.get("params") or {}, req.get("id")
    ok = lambda r: {"jsonrpc": "2.0", "id": i, "result": r}
    if m == "initialize": return ok({"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "ads-mcp", "version": "0.1"}})
    if m == "tools/list":
        return ok({"tools": [{"name": n, "description": t["description"], "inputSchema": t["inputSchema"]} for n, t in TOOLS.items()]})
    if m == "tools/call":
        try: return ok({"content": [{"type": "text", "text": json.dumps(call(p.get("name"), p.get("arguments") or {}), ensure_ascii=False, default=str)}]})
        except (ToolError, D.DataError, TypeError) as e: return ok({"isError": True, "content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}]})
        except Exception: log.exception("tool crashed"); return ok({"isError": True, "content": [{"type": "text", "text": "internal tool error"}]})
    return {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "method not found"}}
