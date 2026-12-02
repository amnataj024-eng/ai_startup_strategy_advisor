# AI Startup Strategy Advisor (Multi-Agent AI System)

Turn a raw startup idea into a complete strategy with **8 collaborating AI agents** orchestrated by **LangGraph**.
Works with the **Groq API** (`llama-3.3-70b-versatile`) or in a fully functional **DEMO mode** with no API key.

## Features
- 8 specialised agents: Idea Analysis, Market Research, Competitor Analysis, Business Model, Financial Planning, Risk Assessment, Growth & Execution, Investor Report
- LangGraph workflow with parallel branches and a shared **Pydantic** state
- Financial engine in pure Python (36-month projection, break-even, cash flow, LTV:CAC, funding need) - the LLM only proposes assumptions
- Honest market research: figures are labelled *verified / assumption / illustrative*; nothing is claimed as verified without a source
- Streamlit dashboard with 10 pages, Plotly charts and a what-if financial simulator
- SQLite project storage, PDF / DOCX / JSON report downloads
- 106 Pytest tests using mocked LLM responses (no network or API key needed)

## Architecture
```
Idea -> [Market || Competitors] -> Business Model -> Financial -> [Risk || Growth] -> Investor Report
```
Every agent tries the LLM (if a key exists), validates the JSON with Pydantic, fills any gaps from its rule-based DEMO logic,
and falls back to DEMO output if the call fails - so the app never crashes because of a missing key or a bad response.

## Dashboard pages
Home - New Analysis - Idea Analysis - Market Research - Competitors - Business Model - Financial Plan - Risk Assessment - Growth Strategy - Investor Report & Export

## Setup on Windows 11 (VS Code)
Requires Python 3.11+ (https://www.python.org/downloads/ - tick "Add python.exe to PATH").

```powershell
cd ai_startup_strategy_advisor
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env              # optional: add GROQ_API_KEY for AI mode
```
In VS Code: *Ctrl+Shift+P -> Python: Select Interpreter -> .venv*.

## Run
```powershell
streamlit run app.py
```
Open http://localhost:8501. With no API key the sidebar shows **DEMO mode**; everything still works.
To use AI mode, put `GROQ_API_KEY=...` in `.env` or paste the key in the sidebar (kept only for the session).

## Test
```powershell
python -m pytest
```

## Project structure
```
app.py                    Streamlit entry point (sidebar + navigation)
advisor/
  models.py               Pydantic models + shared LangGraph state
  graph.py                LangGraph workflow and run_analysis()
  llm.py                  Groq client (JSON mode, retries)
  finance.py              Deterministic financial engine
  knowledge.py            Industry profiles for DEMO mode (illustrative placeholders)
  database.py             SQLite persistence
  reports.py              PDF / DOCX / JSON generation
  charts.py               Plotly figures
  agents/                 The 8 agents (+ base class)
  ui/                     Theme and the 10 dashboard pages
tests/                    Pytest suite (mocked LLM)
```

## Deploy
**Streamlit Community Cloud (free):** push to GitHub (without `.env`), go to https://share.streamlit.io, choose the repo and `app.py`,
and add `GROQ_API_KEY` under *Advanced settings -> Secrets* (`GROQ_API_KEY = "..."`). Leave it empty for a demo-only deployment.
Note: the SQLite file on Community Cloud is not permanent storage.

**Docker:**
```powershell
docker build -t startup-advisor .
docker run -p 8501:8501 -e GROQ_API_KEY=your_key startup-advisor
```

**GitHub:**
```powershell
git init
git add .
git commit -m "AI Startup Strategy Advisor"
git branch -M main
git remote add origin https://github.com/<your-username>/ai-startup-strategy-advisor.git
git push -u origin main
```

## Troubleshooting
- *`streamlit` not recognised*: activate the venv first, or run `python -m streamlit run app.py`.
- *AI call failed warning*: the app fell back to DEMO logic for that agent; check the key, model name and your internet connection.
- *Port busy*: `streamlit run app.py --server.port 8502`.

## Disclaimer
Outputs are AI-assisted planning aids for educational use. Market and financial figures are estimates, not verified data, and not financial, legal or investment advice.
