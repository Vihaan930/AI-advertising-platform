# AdPilot: AI ad-management platform (MCP + multilingual voice)
**All data is SIMULATED (CSV/JSON/MySQL), not live Google/Meta Ads.** Campaign changes go to an overlay (`app_state.json`); datasets are never modified.

Flow: UI -> /api/chat -> agent.py (provider-agnostic LLM) -> /mcp JSON-RPC (tools.py) -> data.py (normalizer) -> CSV | JSON | MySQL.
Layers: read-only analytics = datasets; application state = `app_state.json` (settings, overlay); management ops = mutating tools (preview -> human Confirm -> apply).
Voice: mic -> /api/voice/transcribe (faster-whisper, language forced to the selected one) -> same chat path. TTS plugs in at the marked spot in main.py.
i18n: `locales/<code>/ui.json` (UI + server messages); add a folder to add a language. The agent prompt forces replies in the selected language.

## Setup / run
    pip install -r requirements.txt
    cp .env.example .env        # set LLM_API_KEY (+ LLM_BASE_URL / LLM_MODEL; any OpenAI-compatible endpoint, e.g. Ollama)
    # put Social_Media_Advertising.csv in data/ (JSON files are already there). MySQL: mysql < sql/intelligent_ad_management_dataset.sql, set MYSQL_* in .env
    uvicorn backend.main:app --reload     # open http://localhost:8000

## Tools (backend/tools.py)
Read-only: list_campaigns, get_campaign, search_campaigns, get_campaign_metrics, compare_campaigns, get_platform_summary, get_campaign_performance, calculate_roas/ctr/cpc/cpa, identify_underperforming_campaigns, identify_high_performing_campaigns, simulate_budget_change.
Confirmation required: create_campaign, update_campaign, pause_campaign, resume_campaign, update_campaign_budget.

## Try (Settings -> language, then Assistant)
- EN: "Show me my worst performing campaigns." / "Increase the budget of Monsoon Produce Reels by 30%."
- HI: "इस महीने सबसे अच्छा प्रदर्शन करने वाला अभियान कौन सा है?" / "मेरे सबसे खराब प्रदर्शन वाले अभियान दिखाओ।"
- KN: "ನನ್ನ ಅತ್ಯಂತ ಕಡಿಮೆ ಕಾರ್ಯಕ್ಷಮತೆಯ ಅಭಿಯಾನಗಳನ್ನು ತೋರಿಸಿ."
- Tool without LLM: `curl -X POST localhost:8000/mcp -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"calculate_roas","arguments":{"platform":"meta_ads"}}}'`

## Notes
Flat datasets (CSV, social-style JSON): spend = Acquisition_Cost, conversions = clicks x Conversion_Rate, revenue = spend x ROI (derived; CSV is USD, others INR). Whisper `small` is weak for Kannada; use `large-v3`.
