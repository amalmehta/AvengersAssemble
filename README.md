<img src="docs/images/icon.png" width="96" alt="Avengers Assemble app icon: three caped heroes seen from behind, the lead in red in front">

# Avengers Assemble

**A 30-person company made of world-class AI agents: founders, marketers, designers, software, robotics and electrical engineers, cross-domain researchers, domain experts (neuroscience, physics, biology…) and operators. They critique, question and build on each other's work in feedback loops until it's specific, and multi-armed bandits learn who, on which model, should do each task.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/run-dark.png">
  <img alt="A run: the CEO's plan, which agent and model took each task, reviewer scores, your ratings and the final report" src="docs/images/run-light.png">
</picture>

## How it works

```mermaid
flowchart LR
    G([Your goal + files]) --> CEO[CEO drafts the plan]
    CEO <-- critique --> CF[CTO + Chief Scientist]
    CEO --> H{Domain nobody covers?}
    H -- hire --> X[New domain expert]
    H --> R{Routing bandit<br/>which agent?<br/>kind + domain + wording}
    R --> V{Variant bandit<br/>which model?}
    V --> A[Agent works<br/>web · files · Python]
    A <-- ask --> Col[Colleague]
    A <-- record / read --> KG[(Knowledge graph)]
    A -- new task --> R
    A --> J[Reviewer scores 0–1]
    J -- below the bar --> P[Peer expert critiques] --> A
    J --> L[(Rewards)]
    U([Your 👍 / 👎]) --> L
    L -. learns .-> R
    L -. learns .-> V
    J --> C{CEO: done?<br/>contradictions?}
    C -- follow-ups --> R
    C -- yes --> Rep([Report])
```

<table>
<tr>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/team-graph-dark.png">
  <img alt="Team graph of a run: who handed work to, critiqued, asked or hired whom, with the exchanges behind each edge" src="docs/images/team-graph-light.png">
</picture>
</td>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/knowledge-graph-dark.png">
  <img alt="Knowledge graph of a run: decisions, numbers, assumptions, findings and risks the agents recorded, linked, with a flagged contradiction" src="docs/images/knowledge-graph-light.png">
</picture>
</td>
</tr>
</table>

<table>
<tr>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/bandit-dark.png">
  <img alt="What the bandits have learned: who gets which kind of work" src="docs/images/bandit-light.png">
</picture>
</td>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/bandit-learning-dark.png">
  <img alt="Share of tasks routed to a best agent over 60 offline runs with the 29-agent roster, for wording-aware, kind-only and flat-prior routing" src="docs/images/bandit-learning-light.png">
</picture>
</td>
</tr>
<tr>
<td>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/new-run-dark.png">
  <img alt="New run: a goal, attached files, Upload or drop anywhere or paste" src="docs/images/new-run-light.png">
</picture>
</td>
<td>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/team-dark.png">
  <img alt="The team, grouped like a company: founders, go-to-market, design, engineering, research, domain experts and operations" src="docs/images/team-light.png">
</picture>
</td>
</tr>
</table>

## Links

- **[Website](https://amalmehta.github.io/AvengersAssemble/)**: what it is, and the Mac download
- **[Instructions](docs/INSTRUCTIONS.md)**: set up, run and use it (Mac app and command line)
- **[System design](docs/SYSTEM-DESIGN.md)**: architecture, the feedback loops, bandit maths, protocol, data, trade-offs, limits
- **[File structure](docs/FILE-STRUCTURE.md)**: what's where
