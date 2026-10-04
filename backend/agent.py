"""LLM reasoning layer. Provider-agnostic: implement .chat(messages, tools) -> assistant message and register it in PROVIDERS.
Tools are discovered and called through the MCP JSON-RPC interface (swap _mcp() for an HTTP client to use a remote MCP server)."""
import json, logging, os
from datetime import date
import httpx
from . import data as D, tools as T

log = logging.getLogger("agent")
class LLMError(Exception): pass

class OpenAICompatible:
    """OpenAI, Gemini (OpenAI-compat), Ollama, vLLM, Groq, OpenRouter, ... via base_url."""
    def __init__(self, base, key, model): self.base, self.key, self.model = base.rstrip("/"), key, model
    def chat(self, messages, tools):
        try:
            h = {"Authorization": f"Bearer {self.key}"} if self.key else {}
            r = httpx.post(f"{self.base}/chat/completions", headers=h, timeout=90,
                           json={"model": self.model, "messages": messages, "tools": tools})
            r.raise_for_status(); return r.json()["choices"][0]["message"]
        except Exception as e: raise LLMError(f"{type(e).__name__}: {e}") from e

PROVIDERS = {"openai_compatible": OpenAICompatible}

def provider(st):
    name = st.get("llm_provider") or os.getenv("LLM_PROVIDER", "openai_compatible")
    if name not in PROVIDERS: raise LLMError(f"unknown provider '{name}'")
    return PROVIDERS[name](st.get("llm_base_url") or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
                           os.getenv("LLM_API_KEY", ""), st.get("llm_model") or os.getenv("LLM_MODEL", "gpt-4o-mini"))

SYSTEM = """You are an advertising analytics assistant for SIMULATED Google Ads / Meta Ads data (not live platform data).
Reply ONLY in {lang}, even if tool results are in English; keep campaign names, numbers and currency codes unchanged.
Use tools for every figure and calculation; never compute or invent metrics. Resolve campaign names with search_campaigns first.
Prefix facts from tools with 'Data shows' and your own suggestions with 'AI recommendation' (translate both phrases into {lang}).
Label what-if results as simulations/estimates. Tools that change data return requires_confirmation: describe the before/after
and ask the user to press the Confirm button. Never say a change is done before it is executed.
Active data source: {source}. Today: {today}."""

def _mcp(method, params=None):
    return T.rpc({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})["result"]

def run(history, lang_name, st):
    llm = provider(st)
    spec = [{"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["inputSchema"]}}
            for t in _mcp("tools/list")["tools"]]
    msgs = [{"role": "system", "content": SYSTEM.format(lang=lang_name, source=D.source(), today=date.today())}] + history
    pending, trace = [], []
    for _ in range(6):
        m = llm.chat(msgs, spec)
        msgs.append({k: v for k, v in m.items() if k in ("role", "content", "tool_calls") and v is not None})
        if not m.get("tool_calls"): return {"reply": m.get("content") or "", "pending": pending, "trace": trace}
        for tc in m["tool_calls"]:
            try: args = json.loads(tc["function"]["arguments"] or "{}")
            except ValueError: args = {}
            res = _mcp("tools/call", {"name": tc["function"]["name"], "arguments": args}); txt = res["content"][0]["text"]
            trace.append({"tool": tc["function"]["name"], "args": args, "error": bool(res.get("isError"))})
            if not res.get("isError"):
                d = json.loads(txt)
                if isinstance(d, dict) and d.get("requires_confirmation"): pending.append(d)
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": txt})
    raise LLMError("too many tool-call rounds")
