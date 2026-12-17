# 🐊 Gator Deadline Copilot

**An AI study planner for University of Florida students.** It pulls upcoming assignments from UF Canvas, ranks them by urgency, grade weight and workload, builds a load-balanced two-week study plan, and sends a daily digest with an AI coach note.

Built three ways to show the full automation stack:

| Layer | Tool | What it does |
|---|---|---|
| **Engine** | Python | Canvas API client, scoring model, scheduler, HTML digest, unit tests |
| **Automation** | n8n | 19-node workflow: schedule + webhook triggers, Canvas API calls, scoring, AI coach, Gmail delivery, JSON API for the dashboard |
| **Dashboard** | Lovable | React dashboard with priority list, workload chart, calendar and a live "what-if" planner |

**🔗 Live dashboard: [gator-deadline-copilot.lovable.app](https://gator-deadline-copilot.lovable.app)**

![Lovable dashboard](docs/dashboard.png)

![n8n workflow](docs/n8n-workflow.png)

---

## The problem

Canvas shows *when* things are due, not *what to do first*. A 10-point discussion due tonight and an exam worth 17% of your grade on Monday look the same in a to-do list. Students end up cramming the night before because nothing tells them a big assignment needs to start now.

## How it works

```mermaid
flowchart LR
    A[Schedule 7am weekdays] --> S[Settings]
    B[Manual test] --> S
    C[Dashboard webhook] --> S
    S --> D{Demo mode?}
    D -- yes --> E[Demo semester]
    D -- no --> F[Canvas: courses] --> G[Canvas: assignment groups] & H[Canvas: assignments]
    G & H --> M[Merge + normalize]
    E & M --> P[Score & plan]
    P --> AI[AI coach - OpenAI] --> DG[Build digest] --> GM[Gmail]
    P --> R[JSON response to dashboard]
```

### 1. Priority score (0-100)

Every open assignment gets a score from three signals, so the ranking is explainable instead of a black box:

| Signal | Weight | How it's measured |
|---|---|---|
| **Urgency** | 50% | Exponential decay on hours left, 3-day half-life |
| **Grade impact** | 35% | Share of the final grade, using Canvas assignment-group weights (e.g. 100 of 300 exam points in a 50% group = 16.7%) |
| **Workload pressure** | 15% | Estimated hours of work compared with the focused time left before the deadline |

Each item also gets a **tier** (Overdue / Today / This week / Later), a **risk flag** and plain-English reasons like *"due in 13h; ~2.5h of work; tight on time, start now."*

### 2. Study planner

- Earliest-deadline-first scheduling over a 14-day horizon
- Daily capacity (4h weekdays, 5h weekends, adjustable)
- Work is handed out in 30-minute slices to the **least-loaded day**, so big projects spread out instead of piling up the night before
- Max 2.5h on one assignment per day to avoid burnout
- Anything that can't fit before its deadline is reported as a **conflict**, early enough to do something about it

### 3. Daily digest

An email-safe HTML digest with today's study blocks, the ranked list, a weekly workload view and conflicts. An LLM writes a short coach note from the facts only; if the AI step fails or isn't configured, a rule-based note is used so the pipeline never breaks.

![Digest email](docs/digest-email.png)

---

## Run it

### Python

```bash
pip install -r requirements.txt
python main.py --demo --html digest.html --json plan.json   # demo semester, no login needed
python -m pytest                                            # 9 unit tests

# Real UF Canvas: Canvas > Account > Settings > New Access Token
export CANVAS_TOKEN=...            # never commit this
export OPENAI_API_KEY=...          # optional, enables the AI coach note
python main.py
```

### n8n

1. In n8n, **Import from file** → `n8n/gator-deadline-copilot.workflow.json`
2. Click **Execute workflow** — it runs on the demo semester with zero setup
3. For real data: set `demo_mode = false` in **Settings** and add a Header Auth credential (`Authorization: Bearer <canvas token>`) to the three Canvas nodes
4. Optional: enable **AI coach** (OpenAI key) and **Email me the digest** (Gmail)
5. Publish the workflow to get a live `GET /webhook/gator-copilot` JSON API for the dashboard

The Code-node JavaScript lives in [`n8n/code/`](n8n/code) as real files; `python n8n/build_workflow.py` rebuilds the workflow JSON from them. The JS and Python implementations produce identical scores.

---

## Project structure

```
copilot/
  canvas.py      Canvas REST client with Link-header pagination
  demo.py        realistic demo semester (dates relative to today)
  priority.py    scoring model, tiers, risk, explanations
  planner.py     load-balanced EDF study scheduler + conflict detection
  coach.py       LLM coach note with rule-based fallback
  digest.py      email-safe HTML digest
main.py          CLI
tests/           unit tests (pytest)
n8n/
  code/          JavaScript for each n8n Code node
  build_workflow.py
  gator-deadline-copilot.workflow.json
```

## Use it from an AI assistant

The companion project **[gator-study-mcp](https://github.com/shanaviner01-star/gator-study-mcp)** wraps this engine in an MCP server, so Claude, ChatGPT or Cursor can answer "what should I work on tonight?" with these scores and plans. The engine installs as a package:

```bash
pip install git+https://github.com/shanaviner01-star/gator-deadline-copilot.git
```

## Design choices

- **Demo-first.** Anyone can run it in one command or one click; real Canvas is opt-in.
- **Secrets stay out of code.** Tokens come from environment variables or n8n credentials.
- **AI where it helps, rules where it matters.** Ranking and scheduling are deterministic and testable; the LLM only writes the human-friendly summary.
- **Fail soft.** Every optional step (AI, email, a single Canvas course erroring) can fail without killing the run.

## Ideas for next steps

- Learn real effort estimates from how long past assignments actually took
- Push study blocks to Google Calendar
- Slack/GroupMe reminders for team-project milestones

---

Built by **Shana Viner** · Information Systems, University of Florida · [LinkedIn](https://www.linkedin.com/in/shanaviner)

Demo data is fictional. Not affiliated with the University of Florida or Instructure.
