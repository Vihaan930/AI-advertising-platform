"""FastAPI app: REST for the UI, /mcp JSON-RPC endpoint, i18n, voice (faster-whisper)."""
import json, logging, os, tempfile
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from . import agent as A, data as D, tools as T

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("api"); app = FastAPI(title="Ad Management Platform"); LOC = D.ROOT / "locales"

def locale(code):  # adding a language = adding locales/<code>/ui.json
    f = LOC / code / "ui.json"
    if not f.is_file(): raise HTTPException(400, f"unsupported language '{code}'")
    return json.loads(f.read_text("utf-8"))
def msgs(): return locale(D.state()["settings"]["language"])["msg"]

@app.get("/api/languages")
def languages(): return [{"code": d.name, "name": json.loads((d / "ui.json").read_text("utf-8"))["_name"]} for d in sorted(LOC.iterdir()) if (d / "ui.json").is_file()]
@app.get("/api/locale/{code}")
def get_locale(code: str): return locale(code)
@app.get("/api/settings")
def get_settings(): return D.state()["settings"]  # API keys live only in .env, never here

@app.put("/api/settings")
def put_settings(b: dict):
    s = D.state(); st = s["settings"]
    if "language" in b: locale(b["language"]); st["language"] = b["language"]
    if "source" in b:
        if b["source"] not in D.SOURCES: raise HTTPException(400, "unknown source")
        st["source"] = b["source"]
    for k in ("llm_provider", "llm_model", "llm_base_url", "whisper_model"):
        if k in b: st[k] = str(b[k])
    D.save(s); return st

@app.get("/api/sources")
def sources(): return {"active": D.source(), "sources": [{"id": x, "ready": D.ready(x)} for x in D.SOURCES]}

@app.get("/api/dashboard")
def dashboard(platform: str = None, status: str = None, campaign_id: int = None, date_from: str = None, date_to: str = None):
    try: rs = D.rows(platform=platform, status=status, date_from=date_from, date_to=date_to, ids={campaign_id} if campaign_id else None)
    except D.DataError as e: log.error("%s", e); raise HTTPException(503, msgs()["source_error"])
    t = {}
    for r in rs: t.setdefault(r["date"], []).append(r)
    return {"totals": D.metrics(rs), "campaigns": sorted(D.by_campaign(rs), key=lambda c: -c["spend"])[:50],
            "trend": [{"date": d, "spend": D.metrics(x)["spend"]} for d, x in sorted(t.items())]}

@app.post("/mcp")
def mcp(req: dict): return T.rpc(req)

class Chat(BaseModel): messages: list[dict]
@app.post("/api/chat")
def chat(b: Chat):
    st = D.state()["settings"]; L = locale(st["language"])
    h = [{"role": m["role"], "content": str(m["content"])} for m in b.messages[-12:] if m.get("role") in ("user", "assistant")]
    try: return A.run(h, L["_llm_name"], st)
    except A.LLMError as e: log.error("LLM failure: %s", e); return {"error": L["msg"]["llm_error"]}

class Confirm(BaseModel): token: str; approve: bool = True
@app.post("/api/confirm")
def confirm(b: Confirm):
    m = msgs()
    try: r = T.confirm(b.token, b.approve)
    except T.ToolError: return {"message": m["expired"]}
    return {"message": m["executed"] if r["executed"] else m["cancelled"], **r}

_W = {}

@app.post("/api/voice/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    st = D.state()["settings"]
    name = st.get("whisper_model") or os.getenv("WHISPER_MODEL", "small")

    try:
        from faster_whisper import WhisperModel

        if name not in _W:
            _W[name] = WhisperModel(
                name,
                device=os.getenv("WHISPER_DEVICE", "cpu"),
                compute_type=os.getenv("WHISPER_COMPUTE", "int8")
            )

        data = await audio.read()
        log.info("audio bytes=%d type=%s", len(data), audio.content_type)
        open("debug.webm", "wb").write(data)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as f:
            f.write(data)
            temp_path = f.name

        try:
            segs, info = _W[name].transcribe(
                temp_path,
                language=st["language"],
                vad_filter=True
            )
            text = " ".join(s.text.strip() for s in segs)
            log.info("duration=%.2f after_vad=%.2f", info.duration, info.duration_after_vad)
        finally:
            os.unlink(temp_path)

        if not text:
            raise ValueError("no speech detected")

        return {
            "text": text,
            "language": st["language"],
            "confidence": round(info.language_probability, 3)
        }

    except Exception:
        log.exception("speech recognition failed")
        return JSONResponse({"error": msgs()["stt_error"]}, 422)

app.mount("/", StaticFiles(directory=D.ROOT / "frontend", html=True))
