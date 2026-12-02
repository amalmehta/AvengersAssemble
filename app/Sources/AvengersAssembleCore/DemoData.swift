import Foundation

/// Built-in sample data for screenshot mode and previews. No engine needed.
public enum DemoData {
    public static let runId = "r_7f3c2a"
    public static let goal = "Launch a company selling a home robot that folds laundry"

    public static let agents: [AgentInfo] = [
        AgentInfo(id: "ceo", name: "CEO", role: "Co-founder. Sets direction, plans the company's work, hires, and writes the final report.",
                  skills: ["strategy", "operations"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Founders"),
        AgentInfo(id: "cto", name: "CTO", role: "Co-founder. Technical direction, architecture, build-vs-buy and engineering risk.",
                  skills: ["software", "hardware", "ai"], variants: ["opus-high", "sonnet-medium"], team: "Founders"),
        AgentInfo(id: "chief-scientist", name: "Chief Scientist", role: "Co-founder. Scientific direction across domains: what is physically and biologically possible, and how to prove it.",
                  skills: ["research", "ai", "physics"], variants: ["opus-high", "sonnet-medium"], team: "Founders"),
        AgentInfo(id: "marketer", name: "Growth Marketer", role: "Acquisition channels, funnels, experiments and launch plans.",
                  skills: ["marketing"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Go-to-market"),
        AgentInfo(id: "product-marketer", name: "Product Marketing Lead", role: "Positioning, messaging, pricing pages, competitive narrative and launch.",
                  skills: ["marketing", "product"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Go-to-market"),
        AgentInfo(id: "sales", name: "Head of Sales and Partnerships", role: "Who buys, how they buy, pipeline, pricing negotiations, partnerships and channel deals.",
                  skills: ["marketing", "strategy"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Go-to-market"),
        AgentInfo(id: "product", name: "Product Manager", role: "Turns goals into product specs, user stories, priorities and roadmaps.",
                  skills: ["product", "strategy"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Go-to-market"),
        AgentInfo(id: "product-designer", name: "Product Designer", role: "User research, flows, interaction and visual design for software.",
                  skills: ["design", "product"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Design"),
        AgentInfo(id: "industrial-designer", name: "Industrial Designer", role: "Form, ergonomics, materials, finishes and design for manufacture of physical products.",
                  skills: ["design", "hardware"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Design"),
        AgentInfo(id: "swe", name: "Software Engineer", role: "Designs and writes working software, and tests it.",
                  skills: ["software", "ai"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Engineering"),
        AgentInfo(id: "robotics", name: "Robotics Engineer", role: "Kinematics, control, perception and robot system design.",
                  skills: ["robotics", "hardware", "ai"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Engineering"),
        AgentInfo(id: "hardware", name: "Hardware Engineer", role: "Mechanical design, enclosures, mechanisms, tolerances, BOMs and manufacturing.",
                  skills: ["hardware", "robotics"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Engineering"),
        AgentInfo(id: "electrical", name: "Electrical Engineer", role: "Circuits, power, motor drives, sensors, PCBs, EMC and electrical safety.",
                  skills: ["hardware", "robotics", "physics"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Engineering"),
        AgentInfo(id: "embedded", name: "Embedded and Firmware Engineer", role: "Microcontrollers, firmware, real-time control, drivers and device connectivity.",
                  skills: ["software", "hardware", "robotics"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Engineering"),
        AgentInfo(id: "ai", name: "AI Scientist", role: "Machine learning models, data, training and evaluation plans.",
                  skills: ["ai", "research", "software"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Research", domains: ["ai"]),
        AgentInfo(id: "researcher", name: "Research Lead", role: "Finds facts, prior art, competitors and market numbers, with sources.",
                  skills: ["research", "strategy"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Research"),
        AgentInfo(id: "research-scientist", name: "Cross-domain Research Scientist", role: "Connects methods and results across fields; literature synthesis and experiment design.",
                  skills: ["research", "math", "physics"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Research"),
        AgentInfo(id: "data-scientist", name: "Data Scientist", role: "Statistics, forecasting, experiments, metrics and data pipelines.",
                  skills: ["math", "ai", "research"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Research"),
        AgentInfo(id: "physics", name: "Physicist", role: "Physical modelling, feasibility, energy, materials and first-principles estimates.",
                  skills: ["physics", "math", "hardware"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Domain experts", domains: ["physics"]),
        AgentInfo(id: "math", name: "Mathematician", role: "Proofs, models, optimization and quantitative analysis.",
                  skills: ["math", "physics"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Domain experts", domains: ["mathematics"]),
        AgentInfo(id: "neuroscientist", name: "Neuroscientist", role: "Brain and nervous system: neural recording, BCIs, cognition, neurotech and the literature behind them.",
                  skills: ["research", "ai"], variants: ["opus-high", "sonnet-medium"], team: "Domain experts", domains: ["neuroscience"]),
        AgentInfo(id: "biologist", name: "Biologist", role: "Molecular, cell and synthetic biology; wet-lab feasibility, assays and biotech development.",
                  skills: ["research"], variants: ["opus-high", "sonnet-medium"], team: "Domain experts", domains: ["biology"]),
        AgentInfo(id: "chemist", name: "Chemist", role: "Chemistry and chemical engineering: reactions, processes, scale-up and safety.",
                  skills: ["research", "physics"], variants: ["opus-high", "sonnet-medium"], team: "Domain experts", domains: ["chemistry"]),
        AgentInfo(id: "materials-scientist", name: "Materials Scientist", role: "Materials selection, properties, processing, failure and cost.",
                  skills: ["research", "hardware", "physics"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Domain experts", domains: ["materials"]),
        AgentInfo(id: "physician", name: "Physician Scientist", role: "Clinical medicine, patient safety, clinical trials and medical device and drug regulation.",
                  skills: ["research", "strategy"], variants: ["opus-high", "sonnet-medium"], team: "Domain experts", domains: ["medicine"]),
        AgentInfo(id: "energy-scientist", name: "Energy and Climate Scientist", role: "Batteries, power systems, renewables, grid and climate impact.",
                  skills: ["physics", "hardware", "research"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Domain experts", domains: ["energy"]),
        AgentInfo(id: "operator", name: "Generalist Operator", role: "Chief of staff: hiring plans, processes, legal and compliance basics, vendors and getting things done.",
                  skills: ["operations", "strategy"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Operations"),
        AgentInfo(id: "finance", name: "Head of Finance", role: "Financial models, fundraising, budgets, pricing economics and runway.",
                  skills: ["operations", "math", "strategy"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Operations"),
        AgentInfo(id: "supply-chain", name: "Supply Chain and Manufacturing Lead", role: "Suppliers, contract manufacturing, logistics, quality and landed cost.",
                  skills: ["operations", "hardware"], variants: ["opus-high", "sonnet-medium", "haiku"], team: "Operations"),
        AgentInfo(id: "reviewer", name: "Reviewer", role: "Scores every result from 0 to 1 and lists what would make it better. Its score is the bandits' reward.",
                  skills: [], variants: ["sonnet-medium"], routable: false, team: "Founders"),
        AgentInfo(id: "textile-scientist", name: "Textile Scientist", role: "Hired for this run: fibres, fabrics and how garments deform.",
                  skills: ["research", "physics"], variants: ["opus-high", "sonnet-medium"], team: "Hired experts", domains: ["textiles"], domainGroup: .physical, hired: true),
    ]

    public static let tasks: [AvengersTask] = [
        AvengersTask(id: "t_01", runId: runId, seq: 1, title: "Size the home laundry-robot market",
                  description: "Estimate TAM/SAM/SOM for a countertop robot that folds laundry in US and EU homes. Cite sources and state assumptions.",
                  kind: "research", status: .done, agent: "researcher", variant: "sonnet-medium",
                  summary: "SAM of about $3.1B across 38M dual-income households; early adopters are time-poor families earning over $150k. Willingness to pay clusters at $900–$1,400.",
                  outputPath: "workspace/tasks/01-size-the-market.md", judgeScore: 0.86,
                  judgeRationale: "Clear bottom-up model with cited household data; SOM assumptions are a little optimistic.",
                  userRating: 1, costUsd: 0.21),
        AvengersTask(id: "t_02", runId: runId, seq: 2, title: "Choose positioning and pricing",
                  description: "Pick a beachhead segment, a price point and a business model (hardware margin vs. subscription).",
                  kind: "strategy", dependsOn: ["t_01"], status: .done, agent: "product-marketer", variant: "opus-high",
                  summary: "Lead with ‘get your Sunday back’ for busy families. $1,199 device plus an optional $12/month care plan; target 38% hardware margin by unit 10k.",
                  outputPath: "workspace/tasks/02-positioning-and-pricing.md", judgeScore: 0.81,
                  judgeRationale: "Well argued and consistent with the market sizing; the churn assumption for the care plan needs support.",
                  costUsd: 0.34),
        AvengersTask(id: "t_03", runId: runId, seq: 3, title: "Write v1 product requirements",
                  description: "Define what v1 must fold, how fast, its footprint, noise and safety limits, and what is out of scope.",
                  kind: "product", dependsOn: ["t_01", "t_02"], status: .done, agent: "product", variant: "opus-high",
                  summary: "v1 folds T-shirts, towels and trousers at 25 s per item, fits a 60 cm counter, under 45 dB. Fitted sheets and delicates are out of scope.",
                  outputPath: "workspace/tasks/03-product-requirements.md", judgeScore: 0.91,
                  judgeRationale: "Specific, testable requirements with explicit non-goals. Excellent.",
                  costUsd: 0.29),
        AvengersTask(id: "t_04", runId: runId, seq: 4, title: "Design the gripper and folding mechanism",
                  description: "Propose a mechanism that can grasp, flatten and fold garments within the v1 envelope; estimate BOM.",
                  kind: "hardware", dependsOn: ["t_03"], status: .done, agent: "hardware", variant: "sonnet-medium",
                  summary: "Two 4-DOF arms with soft pinch grippers over a vacuum flattening bed. Estimated BOM $410 at 5k units.",
                  outputPath: "workspace/tasks/04-gripper-design.md", judgeScore: 0.64,
                  judgeRationale: "Plausible concept, but the vacuum bed's power draw and noise are not reconciled with the 45 dB requirement.",
                  userRating: 0, costUsd: 0.31, revisions: 2),
        AvengersTask(id: "t_05", runId: runId, seq: 5, title: "Model fabric behaviour for fold planning",
                  description: "Choose a cloth model that is fast enough to plan folds on-device.",
                  kind: "physics", dependsOn: ["t_04"], status: .done, agent: "textile-scientist", variant: "sonnet-medium",
                  summary: "Mass-spring model with 400 nodes runs at 30 Hz on the target SoC; good enough for towels, weak on knits.",
                  outputPath: "workspace/tasks/05-fabric-model.md", judgeScore: 0.72,
                  judgeRationale: "Reasonable trade-off; validation plan is thin.", costUsd: 0.09, domain: "textiles"),
        AvengersTask(id: "t_06", runId: runId, seq: 6, title: "Plan the perception and manipulation stack",
                  description: "Sensors, software architecture and control loop for grasp → flatten → fold.",
                  kind: "robotics", dependsOn: ["t_04", "t_05"], status: .done, agent: "robotics", variant: "sonnet-medium",
                  summary: "Two RGB-D cameras, garment-corner detection, then scripted fold primitives with visual servoing. ROS 2 on an 8-core ARM board.",
                  outputPath: "workspace/tasks/06-perception-stack.md", judgeScore: 0.83,
                  judgeRationale: "Practical architecture that reuses proven fold primitives.", costUsd: 0.22),
        AvengersTask(id: "t_07", runId: runId, seq: 7, title: "Pick a cloth-recognition model and dataset",
                  description: "Select a model for garment type and corner detection, and a plan to collect training data.",
                  kind: "ai", dependsOn: ["t_06"], status: .done, agent: "ai", variant: "sonnet-medium",
                  summary: "Fine-tune a small vision transformer on 40k labelled images; start from public cloth datasets and add 5k in-house captures.",
                  outputPath: "workspace/tasks/07-cloth-model.md", judgeScore: 0.88,
                  judgeRationale: "Concrete data plan and a sensible model size for the hardware.", userRating: 1, costUsd: 0.19),
        AvengersTask(id: "t_08", runId: runId, seq: 8, title: "Estimate unit economics",
                  description: "Combine BOM, assembly, logistics and support into contribution margin per unit and per subscriber.",
                  kind: "operations", dependsOn: ["t_02", "t_04"], status: .done, agent: "finance", variant: "haiku",
                  summary: "Contribution margin $372 per unit at $1,199; care plan adds $96/yr at 70% attach. Break-even at 21k units.",
                  outputPath: "workspace/tasks/08-unit-economics.md", judgeScore: 0.77,
                  judgeRationale: "Arithmetic checks out; sensitivity table would help.", costUsd: 0.04, revisions: 1),
        AvengersTask(id: "t_09", runId: runId, seq: 9, title: "Build the pre-order landing page",
                  description: "A one-page site with the pitch, a demo GIF placeholder and a $99 refundable pre-order form.",
                  kind: "software", dependsOn: ["t_02"], status: .done, agent: "swe", variant: "haiku",
                  summary: "Static site with Stripe Checkout in test mode, waitlist export to CSV, and a privacy page.",
                  outputPath: "workspace/tasks/09-landing-page/README.md", judgeScore: 0.79,
                  judgeRationale: "Works end to end in test mode; copy could be tighter.", costUsd: 0.06),
        AvengersTask(id: "t_10", runId: runId, seq: 10, title: "Draft the 90-day go-to-market plan",
                  description: "Channels, launch sequence and targets for the first 90 days of pre-orders.",
                  kind: "marketing", dependsOn: ["t_02"], status: .done, agent: "marketer", variant: "haiku",
                  summary: "Creator demos on TikTok and YouTube, a Kickstarter-style pre-order push, and a 500-home beta in Austin. Target 3,000 pre-orders.",
                  outputPath: "workspace/tasks/10-go-to-market.md", judgeScore: 0.69,
                  judgeRationale: "Good channel choices; targets lack a funnel model.", costUsd: 0.03, spawnedBy: "t_02"),
    ]

    /// Who worked with whom in the demo run.
    public static let interactions: [Interaction] = [
        Interaction(id: "i_01", type: "plan_critique", src: "cto", dst: "ceo",
                    text: "Too vague on the hardest risk.\nAsk: add a noise and power budget before any mechanism work."),
        Interaction(id: "i_02", type: "plan_critique", src: "chief-scientist", dst: "ceo",
                    text: "Nobody on the team knows fabrics.\nAsk: hire a textile expert for the cloth model."),
        Interaction(id: "i_03", type: "hire", src: "ceo", dst: "textile-scientist", text: "textiles"),
        Interaction(id: "i_04", taskId: "t_04", type: "consult", src: "hardware", dst: "electrical",
                    text: "What does a 60 W vacuum pump cost us in noise and thermal at a 45 dB budget?",
                    reply: "A 60 W diaphragm pump runs 52–58 dB at 30 cm. Under 45 dB you need a brushless blower below 25 W with a foam-lined plenum, or a pulsed duty cycle near 30%."),
        Interaction(id: "i_05", taskId: "t_04", type: "critique", src: "industrial-designer", dst: "hardware",
                    text: "The bed breaks the noise budget.\nIssue: 60 W pump is ~55 dB.\nAsk: cite a pump part number and an acoustic estimate.",
                    scoreBefore: 0.48, scoreAfter: 0.57),
        Interaction(id: "i_06", taskId: "t_04", type: "critique", src: "electrical", dst: "hardware",
                    text: "Power tree is missing.\nAsk: size the PSU for two arms plus the blower at peak.",
                    scoreBefore: 0.57, scoreAfter: 0.64),
        Interaction(id: "i_07", taskId: "t_06", type: "consult", src: "robotics", dst: "embedded",
                    text: "Can the 8-core ARM board run corner detection at 15 Hz alongside ROS 2?",
                    reply: "Yes with the NPU: 11 ms per frame for a 5M-parameter ViT at INT8, leaving 3 cores free."),
        Interaction(id: "i_08", taskId: "t_08", type: "critique", src: "math", dst: "finance",
                    text: "Margin ignores returns.\nAsk: add a 6% return rate and refurbishment cost.",
                    scoreBefore: 0.66, scoreAfter: 0.77),
        Interaction(id: "i_09", taskId: "t_05", type: "consult", src: "textile-scientist", dst: "physics",
                    text: "Is a 400-node mass-spring model stable at 30 Hz with cotton's bending stiffness?",
                    reply: "Stable with implicit Euler at dt = 33 ms; explicit integration needs dt under 4 ms."),
    ]

    /// The demo run's knowledge graph.
    public static let facts: [Fact] = [
        Fact(id: "f_01", taskId: "t_01", agent: "researcher", type: "number", subject: "Serviceable market",
             claim: "SAM $3.1B: 38M dual-income US and EU households.", source: "census.gov"),
        Fact(id: "f_02", taskId: "t_02", agent: "product-marketer", type: "decision", subject: "Price",
             claim: "$1,199 device plus optional $12/month care plan."),
        Fact(id: "f_03", taskId: "t_03", agent: "product", type: "decision", subject: "Noise budget",
             claim: "Under 45 dB at 1 m while folding."),
        Fact(id: "f_04", taskId: "t_04", agent: "hardware", type: "number", subject: "BOM at 5k units",
             claim: "$410 per unit, including a 22 W brushless blower."),
        Fact(id: "f_05", taskId: "t_04", agent: "electrical", type: "number", subject: "Blower noise",
             claim: "60 W diaphragm pump: 52–58 dB at 30 cm."),
        Fact(id: "f_06", taskId: "t_08", agent: "finance", type: "number", subject: "Contribution margin",
             claim: "$372 per unit at $1,199 after a 6% return rate."),
        Fact(id: "f_07", taskId: "t_05", agent: "textile-scientist", type: "assumption", subject: "Knitwear",
             claim: "Knits fold poorly with a mass-spring model; out of scope for v1."),
        Fact(id: "f_08", taskId: "t_10", agent: "marketer", type: "risk", subject: "Care-plan churn",
             claim: "Churn is assumed at 3%/month, not measured."),
        Fact(id: "f_09", taskId: "t_06", agent: "robotics", type: "finding", subject: "On-device vision",
             claim: "Corner detection runs at 15 Hz on the NPU in 11 ms per frame."),
    ]

    public static let factLinks: [FactLink] = [
        FactLink(src: "f_02", dst: "f_01", relation: "depends_on"),
        FactLink(src: "f_05", dst: "f_03", relation: "contradicts"),
        FactLink(src: "f_04", dst: "f_03", relation: "supports"),
        FactLink(src: "f_06", dst: "f_02", relation: "depends_on"),
        FactLink(src: "f_06", dst: "f_04", relation: "depends_on"),
        FactLink(src: "f_08", dst: "f_06", relation: "refines"),
        FactLink(src: "f_09", dst: "f_03", relation: "supports"),
        FactLink(src: "f_07", dst: "f_03", relation: "refines"),
    ]

    public static let samples: [String: [String: Double]] = [
        "t_03": ["product": 0.84, "product-marketer": 0.61, "product-designer": 0.44],
        "t_04": ["hardware": 0.71, "electrical": 0.68, "robotics": 0.66, "industrial-designer": 0.47, "physics": 0.42],
        "t_07": ["ai": 0.79, "swe": 0.58, "robotics": 0.52, "researcher": 0.47, "math": 0.33],
    ]

    public static let similar: [String: [SimilarTask]] = [
        "t_04": [
            SimilarTask(taskId: "t_s1", title: "Design a soft gripper for picking up towels", kind: "robotics",
                        agent: "hardware", variant: "sonnet-medium", reward: 0.88, similarity: 0.61),
            SimilarTask(taskId: "t_s2", title: "Choose the folding mechanism and actuators", kind: "hardware",
                        agent: "hardware", variant: "opus-high", reward: 0.82, similarity: 0.47),
            SimilarTask(taskId: "t_s3", title: "Gripper force control for delicate fabrics", kind: "robotics",
                        agent: "robotics", variant: "sonnet-medium", reward: 0.74, similarity: 0.33),
        ],
    ]

    public static let report = """
    # Laundry-folding home robot: launch plan

    **Bottom line:** there is a credible $3.1B serviceable market among time-poor, dual-income households. A $1,199 countertop robot with an optional $12/month care plan can reach a **38% hardware margin** by unit 10,000 and break even at about **21k units**.

    ## What we decided
    - **Beachhead:** busy families in the US who already pay for cleaning help.
    - **Product:** folds T-shirts, towels and trousers at 25 s per item; fits a 60 cm counter; under 45 dB.
    - **Tech:** two soft-gripper arms, two RGB-D cameras, a small vision transformer for garment and corner detection.

    ## Open risks
    1. The vacuum flattening bed may break the noise budget. *Hardware is re-checking this.*
    2. Knitwear folds poorly with the current cloth model.
    3. Care-plan churn is assumed, not measured.

    ## Next 90 days
    - Beta with 500 homes in Austin, then a pre-order push aiming for 3,000 deposits.
    - Collect 5k in-house garment images to fine-tune the recognition model.
    """

    public static let runs: [RunSummary] = [
        RunSummary(id: runId, goal: goal, status: "done", createdAt: "2026-10-13T16:42:00Z", spentUsd: 3.84, taskCount: 10, mock: false,
                   report: report, workspace: "/Users/demo/Library/Application Support/Avengers Assemble/runs/\(runId)/workspace"),
        RunSummary(id: "r_51ab90", goal: "Open a specialty coffee subscription for remote teams", status: "budget",
                   createdAt: "2026-10-12T16:10:00Z", spentUsd: 2.00, taskCount: 14),
        RunSummary(id: "r_2c71d4", goal: "Design a low-cost soil sensor for smallholder farms", status: "done",
                   createdAt: "2026-10-11T11:05:00Z", spentUsd: 1.12, taskCount: 9),
        RunSummary(id: "r_0e9d13", goal: "Write a study plan for learning quantum error correction", status: "canceled",
                   createdAt: "2026-10-10T20:31:00Z", spentUsd: 0.18, taskCount: 3, mock: true),
    ]

    public static var bandit: BanditSnapshot {
        var routing: [RoutingArm] = []
        // Deterministic pseudo-random but plausible posteriors: an agent's main skill scores best.
        for agent in agents where agent.routable {
            for (i, kind) in agent.skills.enumerated() {
                let seed = Double((agent.id.unicodeScalars.map { Int($0.value) }.reduce(0, +) * 31 + kind.count * 17) % 100) / 100
                let mean = i == 0 ? 0.74 + seed * 0.16 : 0.38 + seed * 0.3
                let n = i == 0 ? 9 + Int(seed * 14) : 1 + Int(seed * 6)
                let a = 1 + mean * Double(n), b = 1 + (1 - mean) * Double(n)
                routing.append(RoutingArm(kind: kind, agent: agent.id, alpha: a, beta: b, mean: a / (a + b), n: n))
            }
        }
        var variants: [VariantArm] = []
        let profile: [String: (Double, Int)] = ["opus-high": (0.84, 6), "sonnet-medium": (0.78, 14), "haiku": (0.66, 9)]
        for (idx, agent) in agents.enumerated() where agent.routable {
            for v in agent.variants {
                let (m, n) = profile[v] ?? (0.5, 2)
                let jitter = Double((idx * 7 + v.count * 3) % 11) / 100 - 0.05
                let mean = min(0.95, max(0.2, m + jitter))
                let nn = n + (idx % 4)
                let a = 1 + mean * Double(nn), b = 1 + (1 - mean) * Double(nn)
                variants.append(VariantArm(agent: agent.id, variant: v, alpha: a, beta: b, mean: a / (a + b), n: nn))
            }
        }
        return BanditSnapshot(kinds: KindCatalog.defaults.map(\.id), routing: routing, variants: variants)
    }
}
