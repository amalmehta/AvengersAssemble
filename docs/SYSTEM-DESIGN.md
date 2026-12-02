# Avengers Assemble: System Design

Avengers Assemble is a company made of AI agents, sized like a 10–50 person Bay Area start-up: 29 world-class experts (founders, go-to-market, designers, software/robotics/mechanical/electrical/firmware engineers, cross-domain researchers, domain experts and operators) plus a Reviewer. You give it a goal ("launch a company selling a home robot that folds laundry"). The CEO drafts a plan, the CTO and Chief Scientist critique it, and the founders hire a domain expert for any field nobody covers. Two layers of multi-armed bandits decide **which expert** does each task and **which model** it runs on, from the task's kind, domain and wording. While they work, agents **ask each other questions**, **record facts in a shared knowledge graph** and **add tasks to the plan**; a result the Reviewer scores below the bar goes to a **peer expert for critique and back to its author for revision**. Those loops are what push the work from generic to specific. Your 👍/👎 overrides the reviewer, and the bandits learn from the rewards.

## Architecture

```mermaid
flowchart LR
    subgraph Mac["Mac app (SwiftUI)"]
        UI[New Run · Runs · Team · Bandit]
        Settings[Settings ⌘,]
        Feedback[Feedback tab]
        Keychain[(Keychain: API key)]
    end
    subgraph Engine["Python engine: avengers-assemble CLI"]
        Orch[Orchestrator<br/>plan review · hiring · loops]
        Bandits[Routing bandit<br/>+ variant bandits]
        Agents[Agents<br/>YAML roster + hires]
        Tools[Workspace tools<br/>+ sandboxed Python]
        Team[Team tools<br/>ask · record · query · propose]
        KG[Knowledge graph]
        Prov[Provider:<br/>Claude API or offline mock]
    end
    subgraph Data["Data folder"]
        DB[(avengers_assemble.db<br/>runs · tasks · rewards<br/>facts · links · interactions)]
        Runs[runs/&lt;id&gt;/<br/>workspace · report.md · events.jsonl]
        Cfg[settings.json · agents/*.yaml]
    end
    Claude[(Claude API<br/>Opus 5.5 · Sonnet 5.5 · Haiku 4.5<br/>+ web search)]

    UI -- "spawns avengers-assemble run --json<br/>reads JSON lines" --> Orch
    Settings -- writes --> Cfg
    Keychain -- "ANTHROPIC_API_KEY env" --> Orch
    Orch --> Bandits
    Orch --> Agents
    Orch --> Tools
    Orch --> Team
    Team --> KG
    KG --> DB
    Orch --> Prov
    Prov --> Claude
    Bandits -- "rebuilt from rewards" --> DB
    Orch --> DB
    Tools --> Runs
    Agents --> Cfg
```

## Components

| Component | Where | Job |
|---|---|---|
| Mac app | `app/` | The UI. It starts and cancels runs, shows live progress (including critiques, questions, revisions and hires), the run's team graph and knowledge graph, and records your ratings. It also browses past runs, the team and what the bandits have learned. Settings (⌘,), the feedback tab, and upload / drag-anywhere / ⌘V paste for input files live here too. Its icon is drawn in SwiftUI from the same kind palette. It never calls the LLM itself. |
| CLI | `engine/src/avengers_assemble/cli.py` | `avengers-assemble run / runs / show / rate / agents / bandit / kinds / domains`. Every command has `--json`, which is the app's only interface to the engine. |
| Orchestrator | `engine/src/avengers_assemble/orchestrator.py` | Runs one goal: plan → founders' critique → revised plan → hire → route → work (with consults, facts and new tasks) → judge → critique → revise … → review (up to 3 rounds) → report. Runs independent tasks in parallel worker threads, enforces the budget and the task cap, and handles cancellation. |
| Knowledge graph | `engine/src/avengers_assemble/knowledge.py` | Facts (decision, number, assumption, finding, risk) and links (supports, contradicts, refines, depends_on) per run. Finds the facts most relevant to a task by TF-IDF, and lists contradictions for the CEO. |
| Bandits | `engine/src/avengers_assemble/bandit.py` | Thompson sampling with Beta posteriors. The routing bandit has one arm per (kind, agent). Each agent has a variant bandit with one arm per (agent, model variant). Both are contextual: past results count toward a new task in proportion to how alike the wording is. |
| Similarity | `engine/src/avengers_assemble/similarity.py` | TF-IDF vectors over task titles and descriptions, and their cosine similarity. Pure Python, computed locally. |
| Agents | `engine/src/avengers_assemble/agents/*.yaml` → `<data>/agents/` | Name, team, role, skills (task kinds, primary skill first), domains (for domain experts), allowed variants, and a world-class system prompt. 29 routable agents in seven teams plus the non-routable Reviewer; hired experts are saved here too (`hired: true`). Defaults added in a later version are seeded once (tracked in `agents/.seeded`), so deleting one sticks. |
| Tools | `engine/src/avengers_assemble/tools.py` | `write_file`, `read_file`, `list_files` confined to the run's workspace, and `run_python` under macOS `sandbox-exec`. The team tools (`ask_colleague`, `record_fact`, `query_facts`, `propose_task`) are defined here and handled by the orchestrator. `read_file` on an upload returns images and PDFs as native image and document blocks, and Office files as text. Web search is Anthropic's server-side tool. |
| Inputs | `engine/src/avengers_assemble/inputs.py` | Prepares uploads once per run, sandboxed: HEIC → JPEG, TIFF/BMP → PNG, images downscaled to 1568 px; PDF page counts and text; DOCX/XLSX/PPTX → Markdown. Writes the CEO's planning digest. |
| Providers | `engine/src/avengers_assemble/providers.py` | `AnthropicProvider` (Messages API with tools, structured outputs, effort and refusal fallbacks) and `MockProvider` (deterministic offline stand-in with the same interface). |
| Store | `engine/src/avengers_assemble/store.py` | SQLite: `runs`, `tasks`, `facts`, `fact_links` and `interactions`. A task row holds its routing choice, domain, revision count, the task that spawned it, judge score, your rating and cost, so it is also the reward log. |
| Website | `site/index.html` | A static landing page on GitHub Pages (https://amalmehta.github.io/AvengersAssemble/), built by `scripts/build-site.sh` and published by `.github/workflows/pages.yml`. Its Download button points at the latest GitHub release's `AvengersAssemble.zip` (a universal, ad-hoc-signed, not notarized app). |

## Main flows

**A run.** `avengers-assemble run "<goal>" [--input file…]`
1. Uploaded files are copied to `runs/<id>/workspace/inputs/` and **prepared** (see "Uploads" below). The CEO gets a digest of them: name, type, size, pages or dimensions, and an excerpt.
2. **Plan.** The CEO (Opus 5.5, structured JSON output) returns 6–12 tasks, each with a kind (one of 12), a domain (or none) and dependencies.
   - **Founders' review.** The CTO and Chief Scientist (Sonnet 5.5) each critique the draft from their side: a verdict, issues and concrete asks. The CEO revises the plan once with both critiques. Off with `founder_review: false`.
   - **Hiring.** For each domain in the plan that no agent's `domains` covers, the CEO writes the job spec of a world-class expert (title, role, skills, field group, system prompt). It is saved as a YAML agent and joins the team for this and later runs. At most 3 hires per run; off with `hire_experts: false`.
3. Every task whose dependencies have all finished is ready. Up to `max_parallel_tasks` (default 3) ready tasks run at once. For each one:
   - On the main thread, one task at a time, the **routing bandit** draws a sample for each routable agent from its Beta posterior for this task (its kind, domain and wording) and picks the highest.
   - That agent's **variant bandit** picks `opus-high`, `sonnet-medium` or `haiku` the same way. The samples and the 3 most similar past tasks are stored with the task as its routing evidence.
   - The agent's prompt carries the results it depends on, the knowledge-graph facts most relevant to it, and the names of colleagues it can ask. It runs a **tool loop** (up to `max_agent_steps`): web search, workspace files, sandboxed Python, and the team tools below. It writes its deliverable to `workspace/tasks/NN-slug.md` and ends with a 2–3 sentence summary.
   - The **Reviewer** (Sonnet 5.5, structured output) scores the deliverable from 0 to 1 with a one-line rationale and a list of specific fixes.
   - **Critique → revise.** While the score is under `revise_below` (0.8) and fewer than `max_revisions` (2) rounds have run, the routing bandit picks a **peer critic** for the task (never the author), who reviews the deliverable from their expertise with the reviewer's fixes in hand. The critique goes back to the author as a new turn in the **same conversation** (so it keeps everything it read and computed), the author rewrites the file in place, and the Reviewer scores it again. The last score is the reward.
   - The work and the review run on a worker thread. When a task finishes, the scheduler dispatches whatever has just become ready.
4. **Review.** The CEO reads all results and either declares the goal covered or adds up to 5 follow-up tasks (at most 3 rounds).
5. **Report.** The CEO writes `report.md` from the deliverables. If the run stopped early (budget, cancel or error), a plain report is assembled from the task summaries without an LLM call.

Every step emits a JSON-line event. The app renders them live, and they are also appended to `runs/<id>/events.jsonl`. With parallel tasks, events from different tasks interleave; each carries its `task_id`.

**The feedback loops between agents.** Each loop is an edge in the run's team graph (stored in `interactions`, or derived from the task graph):

| Loop | Who → whom | What it does | Limit (setting) |
|---|---|---|---|
| Plan review | CTO, Chief Scientist → CEO | Critique the draft plan; the CEO revises it before work starts | once per run (`founder_review`) |
| Hire | CEO → new expert | Adds a domain expert when the plan needs a field nobody covers | 3 per run (`hire_experts`) |
| Hand-off | dependency's agent → task's agent | Dependent tasks read their dependencies' results | task graph |
| Ask a colleague | agent → colleague | `ask_colleague(question, expertise)`. Agents whose profile (name, role, skills, domains, team) best matches the expertise asked for are short-listed by TF-IDF, then the routing bandit draws among them on the task's kind and the question's wording. One answer, no tools, under 300 words, with the relevant facts in hand | 3 per task (`max_consults`) |
| Knowledge graph | agent ↔ every later agent | `record_fact` stores a decision, number, assumption, finding or risk, linked to earlier facts (`supports`, `contradicts`, `refines`, `depends_on`); `query_facts` searches it; each task's prompt starts with the relevant facts; the CEO's review sees every contradiction and can add a task to resolve it; the final report uses the facts | none |
| New task | agent → whoever is routed | `propose_task` adds a task to the plan at once, depending on the proposer's task, so it starts when that finishes | 2 per task (`max_spawned`), and the run's task cap |
| Critique → revise | peer expert → author | Described above | 2 rounds below 0.8 (`max_revisions`, `revise_below`) |

A colleague answering a question can't itself call tools or ask anyone, so consultations can't recurse. Everything the loops add goes through the same budget check before each call.

**Parallel execution.** Routing stays on the main thread, so bandit decisions are serialized. Tasks dispatched together don't see each other's rewards (batched Thompson sampling). In the mock simulation this didn't change where learning ends up: after 60 runs, 50% of tasks reached the best agent one at a time against 49% three at a time (mean of 4 simulations each, measured with the 10-agent v1 roster). One lock guards spend, the counters, the event stream and the SQLite connection. Provider calls run outside the lock, so they overlap. If a worker hits an error or the budget, the scheduler stops dispatching, waits for tasks in flight to finish, then ends the run. On cancel, workers stop at their next API call and record nothing more.

**Uploads.** Agents read uploads on demand with `read_file`, so you pay for a file only when an agent opens it:

| Upload | Prepared as (once, at run start) | What `read_file` returns |
|---|---|---|
| PNG, JPEG, GIF, WebP | Downscaled to 1568 px on the long edge and under 3.7 MB (WebP that needs resizing becomes JPEG) | The image, as an image block the model sees |
| HEIC/HEIF (iPhone photos) | Converted to JPEG, same size limits | The image |
| TIFF, BMP | Converted to PNG | The image |
| PDF | Page count and extracted text | ≤ 20 pages: the real PDF as a document block (text, tables and figures). Longer: the extracted text of 20 pages and how to page through; `pages: "12-18"` returns up to 20 pages as a real PDF |
| DOCX, XLSX, PPTX | Markdown: headings, paragraphs and tables; sheets as tables (first 200 rows); slides with speaker notes | The Markdown text |
| Text and code | Nothing | The text |
| Anything else | Nothing | A note that it's binary; `run_python` can inspect it (pypdf, python-docx, openpyxl and python-pptx are importable) |

Prepared copies live in `inputs/.prepared/`, hidden from `list_files`; the original stays as uploaded. A file that can't be parsed is reported in the digest and as a `read_file` error; the run continues.

**Rating.** `avengers-assemble rate <task> up|down|clear` stores `user_rating` (1/0/null). Posteriors are rebuilt from the task table on every routing decision, so a rating takes effect on the next task, even mid-run.

**Learning maths.** For a task with reward *r* ∈ [0,1] and weight *w*, the arm gets α += w·r and β += w·(1−r). If you rated the task, *r* is your rating and *w* is `user_rating_weight` (default 3). Otherwise *r* is the judge's score and *w* is 1. The variant arm is paid *r* − `cost_penalty_per_usd` × task cost, so a cheap model that is nearly as good wins over time.

**Routing on what a task says.** A task's kind is coarse. "Design the battery and thermal system" is a hardware task that a physicist may do best. So when choosing for a new task *x*, every past result *i* counts with a kernel weight *k* rather than all or nothing:

- routing: *k* = (1 − *t*)·[same kind] + *t*·cos(*x*, *xᵢ*)
- variants: *k* = (1 − *t*) + *t*·cos(*x*, *xᵢ*)

Here cos is the TF-IDF cosine between the two tasks' titles and descriptions, and *t* is `text_weight` (default 0.5). Each result then adds *k*·w·r to α and *k*·w·(1−r) to β. A past task with similar wording lends its evidence even across kinds, and two tasks of the same kind with different wording no longer share one posterior. With *t* = 0 it is exactly the kind-only bandit. The Bandit view shows the kind-level posteriors (*t* = 0); each task's own evidence appears under "Why this agent".

**Priors.** Routing arms start from the agent's declared skills: primary skill Beta(4,1), secondary skill Beta(1.5,2.5), anything else Beta(1,6). Variant arms start flat at Beta(1,1). With 29 agents, the luckiest of many weak draws wins too often unless non-specialists start well below specialists: in the mock, v1's Beta(2.5,1) / Beta(1,2) sent 32% of tasks to a best agent and these values 60% (3 simulations of 30 runs each; Beta(1,4)/(2.5,1) gave 35–41%, Beta(1,6)/(2,2) 51–53%).

**Domains.** A task may carry a domain (neuroscience, marine biology…), and domain experts list theirs. Kinds that are also domains count as one (a physics task is in the physics domain; `math` ↔ `mathematics`). The prior then moves by one level: a domain expert on a task in its domain, of a kind it does, gets Beta(10,1), and in its domain but another kind, the primary prior; a domain expert outside its domain, or on a task with no domain, steps down one level; a generalist steps down from primary to secondary when the task's domain has an expert on the team. Evidence is unchanged, so a generalist who keeps outscoring the expert still takes over.

**What the simulation shows** (`scripts/bandit_chart.py`; mean of 4 simulations of 60 runs each, 29-agent roster, loops off so it measures routing alone). The mock judge rewards the best agents for each task: usually the kind's specialists (several agents can share a primary skill), but some wording ("battery", "pricing", "gripper"…) calls for a different expert, the way real work does.

| Routing | Best agent, runs 1–10 | Best agent, runs 41–60 |
|---|---|---|
| Kind + task wording (default) | 58% | 59% |
| Kind only | 56% | 54% |
| Kind only, flat priors | 10% | 16% |

With 29 agents, the skill and domain priors do most of the work from the first run; flat priors spread tasks across so many agents that 60 runs barely move them. Learning on top of the priors is now small: wording adds a few points over kind-only, and neither line rises much over 60 runs, because the hidden-expert cases (where the best agent isn't the kind's specialist) are spread across many more arms. With the 10-agent v1 roster the same chart went 35% → 50% (wording) and 36% → 43% (kind only).

## Engine ↔ app protocol

The app finds `uv` and runs `uv run --project <engine> avengers-assemble <command> --json`, with `UV_PROJECT_ENVIRONMENT=<data>/venv` (so no venv is written inside the app bundle) and `ANTHROPIC_API_KEY` from the Keychain.

| Command | Output |
|---|---|
| `run "<goal>" [--input P]… [--mock] [--max-cost $] [--max-tasks N] [--parallel N]` | JSON lines (events below) until `run_finished`. SIGTERM → status `canceled`. |
| `runs` | `[{id, goal, status, created_at, spent_usd, task_count, mock}]`, newest first |
| `show <run_id>` | `{run: {…, report, workspace}, tasks: [Task], facts: [{id, task_id, agent, type, subject, claim, source}], links: [{src, dst, relation}], interactions: [{id, task_id, type (plan_critique/hire/critique/consult), src, dst, text, reply, score_before, score_after}]}` |
| `rate <task_id> up\|down\|clear` | `{ok, task_id, rating}` |
| `agents` | `[{id, name, role, skills, variants, routable, path}]` |
| `bandit` | `{kinds, routing: [{kind, agent, alpha, beta, mean, n}], variants: [{agent, variant, alpha, beta, mean, n}]}` |
| `kinds` | `[{id, name, family}]` |
| `domains` | `[{id, name, group}]`: the default domains and any hired |

Task: `{id, run_id, seq, round, title, description, kind, depends_on, status, agent, variant, summary, output_path, judge_score, judge_rationale, user_rating, cost_usd, routing, domain, revisions, spawned_by}`. `output_path` is relative to `runs/<id>/`. `routing` is `{samples, similar}` as in `task_assigned`, or null for tasks routed before it existed.

| Event | Fields |
|---|---|
| `run_started` | run_id, goal, mock, max_cost_usd, max_tasks |
| `inputs` | files: [{name, kind (`pdf`/`image`/`office`/`text`/`binary`/`unreadable`), bytes, pages, width, height, error}] (only when files were uploaded) |
| `plan` | round, tasks |
| `critique` | stage (`plan`/`task`), task_id (null for the plan), from, to, verdict, issues, asks, score_before |
| `agent_hired` | domain, by, agent: {id, name, role, team, skills, domains, domain_group, variants, routable, hired} |
| `consult` | task_id, from, to, variant, question, answer |
| `fact` | task_id, fact: {id, type, subject, claim, source, agent}, links: [{src, dst, relation}] |
| `task_revised` | task_id, revision, by (the critic), summary, score_before, score_after, cost_usd |
| `task_assigned` | task_id, kind, domain, agent, variant, samples (the Thompson draw for each agent), similar (up to 3 past tasks: task_id, title, kind, agent, variant, reward, similarity) |
| `tool_call` / `agent_text` | task_id, tool + summary / text |
| `task_finished` | task_id, status, summary, output_path, cost_usd |
| `task_scored` | task_id, score, rationale |
| `budget` | spent_usd, max_cost_usd, tasks_done, max_tasks |
| `run_finished` | run_id, status (`done`/`budget`/`canceled`/`error`), report_path, spent_usd |
| `error` | message |

## Where data lives

All data lives in `AVENGERS_HOME`, by default `~/Library/Application Support/Avengers Assemble/`:

| Path | Contents | Written by |
|---|---|---|
| `settings.json` | `mock` (on until the first key is saved), `max_cost_usd` (5), `max_tasks` (60), `user_rating_weight` (3), `cost_penalty_per_usd` (0.2), `max_agent_steps` (10), `max_parallel_tasks` (3), `text_weight` (0.5), `founder_review` (true), `hire_experts` (true), `revise_below` (0.8), `max_revisions` (2), `max_consults` (3), `max_spawned` (2) | App Settings |
| `agents/*.yaml` | The editable roster, seeded from the defaults on first use | You |
| `avengers_assemble.db` | Runs and tasks (the reward log) | Engine |
| `runs/<id>/workspace/` | `inputs/` (your uploads, with model-ready copies in `inputs/.prepared/`) and `tasks/` (deliverables), plus any code or data the agents made | Agents |
| `runs/<id>/report.md`, `events.jsonl` | The final report and the full event log | Engine |
| `feedback.jsonl` | Feedback-tab entries (local only) | App |
| `venv/` | The engine's Python environment when launched from the app | uv |

The API key lives only in the macOS Keychain (service "Avengers Assemble"). It is passed to the engine as an environment variable and is never written to disk. The Python sandbox starts with an empty environment, so code the agents write can't read the key.

**From the old name.** The project was called Suite of Agents until 2026-10-14. The first time the app or the `avengers-assemble` command runs, it moves a `Suite of Agents` data folder to `Avengers Assemble` and deletes the Python environment inside, which holds absolute paths and is rebuilt on the next run; if both folders exist, nothing moves. The engine then renames `suite.db` to `avengers_assemble.db` the same way. A saved API key moves to the new Keychain entry when first read, and the app's uv and engine overrides carry over from the old bundle ID. Internal names changed on 2026-11-02: the `suite` command and Python package are now `avengers-assemble` and `avengers_assemble`, the Swift targets are `AvengersAssemble` and `AvengersAssembleCore`, and `SUITE_HOME` and `SUITE_ENGINE_DIR` are now `AVENGERS_HOME` and `AVENGERS_ENGINE_DIR`, with no fallback to the old variables.

## Key design decisions and trade-offs

- **Two processes (Swift UI + Python engine) over one Swift app.** Python has the official Anthropic SDK and is easy to script, test and run headless (`avengers-assemble run …` works without the app). The cost is a `uv` dependency and a JSON protocol to keep in sync.
- **Thompson sampling over UCB or ε-greedy.** It handles fractional rewards and informative priors naturally, explores in proportion to uncertainty, and has no tuning constant. Contextual variants like LinUCB need far more data than one person's runs; a kernel over past results keeps the same Beta posteriors, priors and explanations.
- **Posteriors recomputed from the task table** rather than stored as counters. Ratings and edits to priors apply retroactively, and nothing can drift out of sync. The cost is O(tasks) per decision, which is trivial at this scale.
- **Kinds plus domain plus wording as the routing context.** Twelve fixed kinds keep the arm count manageable (12 × 29 routing arms), give the app a stable colour scheme, and carry the skill priors. Domains are open-ended (the founders can hire for a new one), so they shift priors rather than adding arms. Task wording refines both through the similarity kernel.
- **Loops over a bigger single pass.** Specificity comes from someone else pushing back: a peer critic asks for the part number, the source, the number checked in Python; a colleague answers the one question outside the author's field; the knowledge graph makes the next agent reuse a number instead of inventing a new one, and makes disagreements visible. The cost is more calls per task, which the Teamwork settings and the budget cap bound. Revisions continue the author's own conversation, so it keeps what it read and computed, at the cost of a longer context.
- **The reward is the final score.** A task's routing reward is its score after the last revision, so an agent who needs critique to get there is still credited with the result. The critic isn't rewarded (its effect is stored as score before → after on the interaction, for later use).
- **Hired experts are saved.** A hire is an ordinary YAML agent, so the bandits keep learning about it in later runs and you can edit or delete it. The trade-off: the roster grows with every new domain until you prune it.
- **Local TF-IDF over embeddings.** It is free, offline, deterministic and works with the mock. The cost: it matches shared words, not paraphrase ("BOM" and "bill of materials" don't match). Posteriors are recomputed per decision in O(number of past tasks), fine for thousands of tasks.
- **LLM judge + weighted human rating.** The judge makes learning automatic. Your rating outranks it 3:1 because the judge can share the agents' blind spots.
- **Parallel tasks on threads, routing on one thread.** Agent work is almost entirely waiting on the API, so threads give real overlap without the cost of extra processes. Keeping routing serialized keeps bandit decisions simple and lets tests reason about them. The trade-offs: batched decisions use slightly staler posteriors, and the budget check happens before each call, so with N tasks in flight a run can overshoot its cap by up to N calls. Set "Tasks at once" to 1 for exact sequential behaviour.
- **Uploads read natively, on demand, rather than converted to text up front.** Claude reads a PDF's tables and figures and sees an image as it is, which no text conversion keeps; and a file costs tokens only when an agent opens it. The trade-off: an opened file stays in that agent's conversation, so it's re-sent on each later step of the task (a 20-page PDF is tens of thousands of tokens per step). The 20-page cap bounds one read, and downscaling at ingestion keeps images small, sized before any request carries them, never edited afterwards.
- **Safety.** No send, buy or publish tools. Code runs in a `sandbox-exec` profile that denies network access and writes outside the workspace. Uploads are untrusted, so parsing them is sandboxed too: PDFs and Office files are parsed in a child process under that same profile, with a 90 s limit. Images are decoded only by Apple's `sips`, under a profile that also allows the per-user temp folder `sips` needs (still no network, and nothing in your home folder). Every run has a dollar cap and a task cap. Opus and Sonnet requests use `fallbacks: "default"`, so a safety-classifier decline is retried on Anthropic's recommended fallback model instead of failing the task.
- **Offline mock as a first-class provider.** The whole system (app included) runs, demos and tests with no key and no cost. The mock judge rewards specialists, domain experts in their field, stronger models and each revision, with noise, so bandit learning and every loop are observable. Mock agents consult, record facts (a math agent contradicts an earlier fact), propose a task from research work, and rewrite their deliverable when asked to revise.

## Testing

`cd engine && uv run pytest`:
- **Bandits.** The skill prior favours specialists. Learning overrides a wrong prior. Your rating replaces and outweighs the judge. The variant bandit pays for cost.
- **Tools.** Path escapes are rejected. The sandbox blocks network access and writes outside the workspace.
- **Uploads.** Each format end to end: short PDFs come back native and long ones as text with working page ranges (checked by reading the sliced PDF); bad ranges are rejected. Large images are downscaled; HEIC becomes JPEG and TIFF becomes PNG, with originals untouched. DOCX/XLSX/PPTX become Markdown with tables and notes. Broken and binary files fail gracefully, and prepared copies stay hidden. Both conversion sandboxes block network and writes outside their allowed folders. A mock run gives every agent the PDF as a native document. Through the fake transport, the plan prompt carries the digest and the upload reaches the API as a `document` block inside `tool_result`.
- **Orchestration (mock).** A full run covers the event sequence, both rounds, inputs copied, the report and the event log. The budget cap and task cap each stop a run cleanly with a report. Learning across runs is checked too.
- **Real provider via fake HTTP transport.** The exact request shape is checked: model IDs, effort, `fallbacks: "default"` with its beta header, tool list, the web-search tool version per model, structured outputs and cost arithmetic. A whole run is driven against scripted API replies, including the tool loop echoing assistant blocks unchanged.
- **Parallel execution.** Overlap reaches the limit and dependencies are respected (no task starts before its dependencies finish). Parallel runs are faster than sequential ones, and a limit of 1 never overlaps. The task cap counts dispatched tasks. The budget cap and worker errors drain tasks in flight with none left `running`. Concurrent `run_python` calls don't collide.
- **Text routing.** Tokenizing and cosine. `text_weight` 0 is exactly kind-only. Similar wording carries evidence across kinds, and none transfers without shared words. Wording splits one kind between two agents where kind-only can't. The variant bandit learns per wording (Opus for proofs, Haiku for summaries). The closest past tasks are listed in order. Old databases gain the `routing` column. Runs store their routing evidence and `show` returns it.
- **Team and loops** (`tests/test_team_loops.py`). The roster is 25–50 world-class agents in seven teams, domain experts have domains, and new defaults are seeded into an old agents folder once (a deleted one stays deleted). A domain expert leads in its domain and steps back outside it; physics tasks imply the physics domain; `exclude` keeps an author out. The co-founders critique the plan before the first task and the CEO's revision acts on it; the review can be turned off. An uncovered domain gets one hire, saved as YAML and kept for the next run, which doesn't hire again. Low scores get critiques from someone other than the author, at most `max_revisions` rounds, scores before → after are stored, and the revision rewrites the same deliverable; a bar of 0 means no revisions. Consults reach a different agent and store the answer; a limit of 0 blocks them. Proposed tasks depend on their parent and run after it; a limit of 0 blocks them. Facts and links are stored, a contradiction is recorded and reaches the CEO's review prompt, and later tasks see earlier facts. `show` returns the graphs, `domains` and `agents` the new fields. Turns stay alternating when a revision follows tool results, and old databases gain the new columns.
- **CLI.** Every `--json` command, plus SIGTERM → `canceled` (with parallel tasks in flight).
- **App.** `cd app && swift test` covers event and routing-evidence decoding, the teamwork events (critique, consult, fact, revision, hire) and fields, the team graph (hand-offs, spawns, critiques and consults with counts) and knowledge graph (contradictions, dangling links dropped), the company-shaped demo roster, the domain palette (groups in their hue ranges, readable in both modes, siblings 14° apart), a streamed run with a pasted image (agents receive it as an image), settings, and the colour palette (families share a hue range; siblings are distinguishable). With `AVENGERS_ENGINE_DIR` set, it also checks that real `show` output carries routing evidence.

## Known limits

- The feedback loops, the 29-agent roster and hiring have run only against the offline mock and a fake HTTP transport, not the live API. Their real cost and how much more specific they make the work are unmeasured; the budget cap bounds a run either way.
- With 29 agents, routing leans on the declared skills and domains; learning beyond them is slow (see the simulation). A wrong skill list in an agent's YAML matters more than before.
- The critic isn't rewarded, so the bandits don't yet learn who gives useful critiques; the score change is stored for that.
- Hiring is keyed on the exact domain string the planner writes; "marine biology" and "oceanography" would be two hires. Hired agents accumulate until you delete their YAML.
- Tasks spawned by an agent aren't checked for hiring (hiring happens on the main thread, at planning and review).

- The live Claude path has had one real run (2026-10-27, $0.53 against a $0.50 cap): Opus planning, Sonnet and Haiku agents, web search, sandboxed Python, file tools, reviewer scores, the budget stop and the report all worked. It showed that web search can hit its per-request limit early, and that a task stopped at the budget cap shows $0 on its own row (its spend is still in the run total).
- With several tasks in flight, a run can overshoot its cost cap by up to one API call per running task.
- Task similarity is lexical (TF-IDF). Paraphrases with no shared words don't match, and very short task descriptions give weak signals.
- Wording-aware routing pays off only after many runs, and its gain in simulation is moderate (43% → 50% best-agent routing). The mock's variant rewards don't depend on wording, so the variant side is covered by unit tests, not simulation.
- `sandbox-exec` is deprecated by Apple (though still functional). It confines writes and network access, not CPU or memory beyond the 60 s timeout.
- Costs are computed from list prices in `config.py` and must be updated when prices change. On a refusal fallback, all attempts are priced at the requested model's rates.
- A PDF longer than 20 pages comes back as extracted text unless an agent asks for a page range; a scanned PDF has no text layer, so its pages must be opened by range to be read.
- An opened PDF or image is re-sent on every later step of that agent's task, which adds cost on long tasks.
- Image conversion needs macOS (`sips`). Spreadsheets show their first 200 rows per sheet as text; formulas appear as their last saved values.
- Preparing uploads takes about 1–2 s per file, longer for very large photos (a 20 MB HEIC took about 10 s).
- The app needs `uv` installed (`curl -LsSf https://astral.sh/uv/install.sh | sh`).
