# Instructions

## Requirements

- macOS 14 or later
- [uv](https://docs.astral.sh/uv/), which runs the Python engine and installs Python 3.12 for it:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- Xcode or the Command Line Tools (Swift 5.9+), only to build the app
- An Anthropic API key for real runs. Without one, everything runs on the offline mock: no API calls, no cost.

## Download the Mac app

Get it from the [website](https://amalmehta.github.io/AvengersAssemble/) or the latest [GitHub release](https://github.com/amalmehta/AvengersAssemble/releases/latest). It runs on Apple silicon and Intel Macs.

1. Unzip it and move **Avengers Assemble** to Applications.
2. The app isn't notarized by Apple, so macOS blocks it the first time you open it. Go to **System Settings → Privacy & Security** and click **Open Anyway**.
3. You still need uv (see Requirements).

## Build and open the Mac app

```bash
./scripts/build-app.sh
```

```bash
open "build/Avengers Assemble.app"
```

The first launch takes about 20 seconds while uv sets up the engine's Python environment in the data folder. During development you can skip the bundle: `cd app && swift run AvengersAssemble`.

## Use it

1. **Settings (⌘,).** Paste your Anthropic API key. It's stored in the macOS Keychain. Set the cost cap per run (default $5), the task cap (default 60), and **Tasks at once** (default 3; independent tasks run side by side). Under **Teamwork**, choose whether the co-founders review the plan and whether the founders may hire experts, the score below which a result is critiqued and revised (default 0.80), and how many revision rounds (2), questions to colleagues (3) and added tasks (2) each task allows. Set a loop to 0 to turn it off; each one costs API calls. With no key, or with **Use offline mock** on, runs use the mock. Mock is on until you save your first key; saving it switches mock off.
2. **New Run.** Type a goal, e.g. "Launch a company selling a home robot that folds laundry", or one that needs a field: "Build a non-invasive brain–computer interface for stroke rehab". Give the team files with **Upload…**, by dropping them anywhere on the window, or by pasting with ⌘V. Press **Start**.
   - Agents see **images** (PNG, JPEG, GIF, WebP, HEIC, TIFF, BMP) and **PDFs** as they are: pictures, tables and figures, not just text. A PDF over 20 pages is read 20 pages at a time.
   - **Word, Excel and PowerPoint** files are converted to text and tables. Other text files are read as they are.
   - The CEO plans with a short summary of every file; agents open the full files when their task needs them.
3. Watch the run. The CTO and Chief Scientist critique the CEO's draft plan and the CEO revises it; if a task needs a domain nobody on the team covers, the founders hire an expert for it (they stay on the team for later runs). The plan appears, then each task shows which agent and model the bandits picked and **why**: the sampled scores, and the similar past tasks whose results counted. It also shows what tools the agent used, its reviewer score and its cost. The same explanation is kept for past runs. While working, agents ask colleagues questions, record decisions, numbers, assumptions and risks in the shared knowledge graph, and add follow-up tasks. A result the Reviewer scores below the bar goes to a peer expert for a critique, then back to its author for a revision; the task's **Teamwork** section shows each exchange and the score before → after. Switch the left pane to **Team Graph** to see who handed work to, critiqued, asked or hired whom (click an agent to focus on it), or to **Knowledge Graph** to see the facts, how they link, and any contradictions the founders must resolve. **Cancel** stops the run cleanly and still writes a report.
4. **Rate results.** 👍/👎 on any task overrides the reviewer's score and counts 3× (adjustable in Settings). Ratings change routing from the very next task. **Task wording weight** in Settings (default 0.5) sets how much a task's wording, not just its kind, decides who gets it; 0 routes on kind alone.
5. **Read the report** at the bottom of the run, or click **Open Output** to see a task's files in Finder.
6. **Team** shows every agent, grouped like a company: Founders, Go-to-market, Design, Engineering, Research, Domain experts, Operations, and anyone the founders hired. **Open Agents Folder** lets you edit their YAML: prompts, skills, domains, team, allowed models. Add a file to add an agent; give it `domains:` to make it the lead on tasks in those fields. Agents added to the defaults in a new version are copied in once; deleting one keeps it deleted.
7. **Bandit** shows what has been learned: who gets which kind of work, and which model each agent does best on.
8. **Feedback** (bottom-right corner) saves a note to `feedback.jsonl` in the data folder.

## Command line

The engine works without the app:

```bash
cd engine && uv run avengers-assemble run "Start a drone delivery company for rural pharmacies" --mock
```

| Command | What it does |
|---|---|
| `avengers-assemble run "<goal>" [--input FILE]… [--mock] [--max-cost 5] [--max-tasks 60] [--parallel 3]` | Run a goal (add `--json` for the event stream) |
| `avengers-assemble runs` | List runs |
| `avengers-assemble show <run_id>` | Tasks, scores, the team graph, the knowledge graph and the report for one run |
| `avengers-assemble rate <task_id> up\|down\|clear` | Rate a result |
| `avengers-assemble agents` | The team by group, and where their YAML files live |
| `avengers-assemble domains` | Fields the team covers (default domains plus any hired) |
| `avengers-assemble bandit` | Routing posterior means, by kind and agent |

`ANTHROPIC_API_KEY` must be set for real runs. `AVENGERS_HOME` changes the data folder (default `~/Library/Application Support/Avengers Assemble/`).

## Test

```bash
cd engine && uv run pytest
```

```bash
cd app && AVENGERS_ENGINE_DIR="$PWD/../engine" swift test
```

Without `AVENGERS_ENGINE_DIR`, the three engine integration tests are skipped.

## Regenerate the README images

```bash
"build/Avengers Assemble.app/Contents/MacOS/AvengersAssemble" --screenshots docs/images
```

```bash
uv run --project engine python scripts/bandit_chart.py
```

## Website and releases

The website is `site/index.html`, a single page that uses the images in `docs/images`. GitHub Pages publishes it on every push to `main` that touches it (`.github/workflows/pages.yml`). To preview it locally:

```bash
./scripts/build-site.sh
```

```bash
python3 -m http.server 8765 --directory build/site
```

To publish a new version of the app, build the universal zip and attach it to a release. The website's Download button always points at the latest release's `AvengersAssemble.zip`.

```bash
./scripts/package-release.sh
```

```bash
gh release create v1.1.0 build/AvengersAssemble.zip --title "Avengers Assemble 1.1" --generate-notes
```

## Change the app icon

The icon is drawn in code, in `app/Sources/AvengersAssemble/AppIcon.swift`. After editing it, regenerate `app/Resources/AppIcon.icns` and `docs/images/icon.png`, then rebuild the app:

```bash
./scripts/make-icon.sh
```

## Costs

Each run stops at its cost cap. The feedback loops make a run several times more thorough and several times more expensive than one pass: the founders' plan review is 3 extra calls, each revision round is a critique, more agent steps and another review, and each question to a colleague is one call. Live costs with the loops on haven't been measured yet; the $5 default cap bounds any run, and lowering the Teamwork settings spends less. With several tasks running at once, it can go over by up to one API call per running task. List prices per million tokens (input/output): Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 4.5 $1/$5. Web search is $10 per 1,000 searches. The CEO plans on Opus, the Reviewer scores on Sonnet, and specialists run on whichever model their variant bandit picks.
