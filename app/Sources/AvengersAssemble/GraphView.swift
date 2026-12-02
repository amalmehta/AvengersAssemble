import AvengersAssembleCore
import SwiftUI

// MARK: - Colours for edges and facts

/// Edge colours, grouped by what the link does: feedback (critiques) is warm, information (hand-offs,
/// questions) is cool, growth (new tasks, hires) is green.
enum GraphColors {
    static func edge(_ kind: String) -> Color {
        switch kind {
        case EdgeKind.critique.rawValue: return Color(light: 0xD9480F, dark: 0xFF8A50)
        case EdgeKind.planCritique.rawValue: return Color(light: 0xB8860B, dark: 0xF2C94C)
        case EdgeKind.consult.rawValue: return Color(light: 0x1C7ED6, dark: 0x74C0FC)
        case EdgeKind.handoff.rawValue: return Color(light: 0x6E7FA3, dark: 0xA5B4D6)
        case EdgeKind.spawn.rawValue: return Color(light: 0x2B8A3E, dark: 0x69DB7C)
        case EdgeKind.hire.rawValue: return Color(light: 0x0B7285, dark: 0x66D9E8)
        // Knowledge-graph relations
        case "contradicts": return Color(light: 0xC92A2A, dark: 0xFF6B6B)
        case "supports": return Color(light: 0x2B8A3E, dark: 0x69DB7C)
        case "refines": return Color(light: 0x1C7ED6, dark: 0x74C0FC)
        default: return Color(light: 0x6E7FA3, dark: 0xA5B4D6)
        }
    }

    static func dashed(_ kind: String) -> Bool {
        [EdgeKind.consult.rawValue, EdgeKind.planCritique.rawValue, "contradicts", "depends_on"].contains(kind)
    }

    /// Fact types: commitments (decisions, numbers) are blues, uncertain ones (assumptions, risks) warm,
    /// findings green.
    static func fact(_ type: String) -> Color {
        switch type {
        case "decision": return Color(light: 0x3B5BDB, dark: 0x91A7FF)
        case "number": return Color(light: 0x1098AD, dark: 0x66D9E8)
        case "assumption": return Color(light: 0xE67700, dark: 0xFFC078)
        case "risk": return Color(light: 0xC92A2A, dark: 0xFF8787)
        default: return Color(light: 0x2B8A3E, dark: 0x8CE99A)
        }
    }

    static let relationNames: [(String, String)] = [("supports", "Supports"), ("refines", "Refines"),
                                                    ("contradicts", "Contradicts"), ("depends_on", "Depends on")]
    static let factTypes: [(String, String)] = [("decision", "Decision"), ("number", "Number"),
                                                ("assumption", "Assumption"), ("finding", "Finding"), ("risk", "Risk")]
}

extension Color {
    init(light: UInt32, dark: UInt32) {
        self.init(nsColor: NSColor(name: nil) { appearance in
            let isDark = [.darkAqua, .vibrantDark].contains(appearance.bestMatch(from: [.darkAqua, .aqua, .vibrantDark, .vibrantLight]))
            let c = RGB(hex: isDark ? dark : light)
            return NSColor(srgbRed: c.r, green: c.g, blue: c.b, alpha: 1)
        })
    }
}

// MARK: - The canvas

/// Draws a graph laid out on a unit square: curved, arrowed edges (thicker with more traffic) and labelled
/// nodes. Clicking a node selects it; edges touching it are highlighted and the rest fade.
struct GraphCanvas: View {
    var graph: Graph
    var nodeColor: (GraphNode) -> Color
    var nodeSymbol: (GraphNode) -> String?
    var labelWidth: CGFloat = 120
    @Binding var selected: String?

    var body: some View {
        GeometryReader { geo in
            let size = geo.size
            let r: CGFloat = 15
            ZStack {
                Canvas { ctx, _ in
                    for e in graph.edges {
                        guard let a = graph.node(e.src), let b = graph.node(e.dst) else { continue }
                        let lit = selected == nil || selected == e.src || selected == e.dst
                        let color = GraphColors.edge(e.kind).opacity(lit ? 0.9 : 0.12)
                        let p0 = point(a, size), p1 = point(b, size)
                        let path = curve(from: p0, to: p1, radius: r + 3)
                        let width = min(1.2 + CGFloat(e.count) * 0.8, 5)
                        ctx.stroke(path.line, with: .color(color),
                                   style: StrokeStyle(lineWidth: width, lineCap: .round,
                                                      dash: GraphColors.dashed(e.kind) ? [5, 4] : []))
                        ctx.fill(path.head, with: .color(color))
                    }
                }
                ForEach(graph.nodes) { n in
                    let p = point(n, size)
                    let c = nodeColor(n)
                    let dim = selected != nil && selected != n.id && !neighbours.contains(n.id)
                    VStack(spacing: 3) {
                        ZStack {
                            Circle().fill(c.opacity(0.18))
                            Circle().strokeBorder(c, lineWidth: selected == n.id ? 3 : 1.5)
                            if let s = nodeSymbol(n) {
                                Image(systemName: s).font(.system(size: 12, weight: .semibold)).foregroundStyle(c)
                            }
                        }
                        .frame(width: r * 2, height: r * 2)
                        Text(n.label)
                            .font(.caption2.weight(selected == n.id ? .semibold : .regular))
                            .multilineTextAlignment(.center)
                            .lineLimit(2)
                            .frame(width: labelWidth)
                    }
                    .opacity(dim ? 0.3 : 1)
                    .position(x: p.x, y: p.y + 10)
                    .onTapGesture { selected = selected == n.id ? nil : n.id }
                    .help(n.label)
                }
            }
        }
    }

    private var neighbours: Set<String> {
        guard let s = selected else { return [] }
        return Set(graph.edges.flatMap { e -> [String] in e.src == s ? [e.dst] : e.dst == s ? [e.src] : [] })
    }

    private func point(_ n: GraphNode, _ size: CGSize) -> CGPoint {
        let pad: CGFloat = 40
        return CGPoint(x: pad + n.x * (size.width - 2 * pad), y: pad + n.y * (size.height - 2 * pad) - 8)
    }

    /// A gently bowed line from a to b that stops short of the target node, with an arrowhead there.
    private func curve(from a: CGPoint, to b: CGPoint, radius: CGFloat) -> (line: Path, head: Path) {
        let dx = b.x - a.x, dy = b.y - a.y, len = max(hypot(dx, dy), 1)
        let ux = dx / len, uy = dy / len
        let start = CGPoint(x: a.x + ux * radius, y: a.y + uy * radius)
        let end = CGPoint(x: b.x - ux * radius, y: b.y - uy * radius)
        let bow = min(len * 0.12, 30)
        let ctrl = CGPoint(x: (start.x + end.x) / 2 - uy * bow, y: (start.y + end.y) / 2 + ux * bow)
        var line = Path()
        line.move(to: start)
        line.addQuadCurve(to: end, control: ctrl)
        let tx = end.x - ctrl.x, ty = end.y - ctrl.y, tl = max(hypot(tx, ty), 1)
        let vx = tx / tl, vy = ty / tl, s: CGFloat = 8
        var head = Path()
        head.move(to: end)
        head.addLine(to: CGPoint(x: end.x - vx * s - vy * s * 0.5, y: end.y - vy * s + vx * s * 0.5))
        head.addLine(to: CGPoint(x: end.x - vx * s + vy * s * 0.5, y: end.y - vy * s - vx * s * 0.5))
        head.closeSubpath()
        return (line, head)
    }
}

struct LegendItem: View {
    var color: Color
    var text: String
    var dashed = false
    var dot = false

    var body: some View {
        HStack(spacing: 5) {
            if dot {
                Circle().fill(color).frame(width: 9, height: 9)
            } else {
                Canvas { ctx, size in
                    var p = Path()
                    p.move(to: CGPoint(x: 0, y: size.height / 2))
                    p.addLine(to: CGPoint(x: size.width, y: size.height / 2))
                    ctx.stroke(p, with: .color(color), style: StrokeStyle(lineWidth: 2, dash: dashed ? [4, 3] : []))
                }
                .frame(width: 20, height: 8)
            }
            Text(text).font(.caption).foregroundStyle(.secondary)
        }
    }
}

// MARK: - Team graph

struct TeamGraphView: View {
    @Environment(AppModel.self) private var model
    var state: RunState
    @State private var selected: String?

    var body: some View {
        let graph = GraphBuilder.team(tasks: state.tasks, interactions: state.interactions, agents: model.agents)
        VStack(spacing: 0) {
            if graph.isEmpty {
                ContentUnavailableView("No teamwork yet", systemImage: "point.3.connected.trianglepath.dotted",
                                       description: Text("Hand-offs, critiques and questions between agents appear here as the run goes."))
            } else {
                FlowLayout(spacing: 12, lineSpacing: 6) {
                    ForEach(EdgeKind.allCases, id: \.self) { k in
                        LegendItem(color: GraphColors.edge(k.rawValue), text: k.displayName,
                                   dashed: GraphColors.dashed(k.rawValue))
                    }
                }
                .padding(.horizontal, 16).padding(.top, 10)
                GraphCanvas(graph: graph, nodeColor: { n in agentColor(n.id) },
                            nodeSymbol: { n in Naming.agentSymbol(n.id) }, selected: $selected)
                    .frame(minHeight: 340)
                Divider()
                exchanges
                    .frame(height: 210)
            }
        }
    }

    private func agentColor(_ id: String) -> Color {
        guard let kind = model.agents.first(where: { $0.id == id })?.skills.first else { return .secondary }
        return Color.kind(kind, family: model.kindFamily(kind))
    }

    /// The conversations behind the edges: newest first, filtered to the selected agent.
    private var exchanges: some View {
        let items = state.interactions.filter { selected == nil || $0.src == selected || $0.dst == selected }.reversed()
        return ScrollView {
            LazyVStack(alignment: .leading, spacing: 10) {
                Text(selected.map { "Exchanges with \(model.agentName($0))" } ?? "Exchanges")
                    .font(.headline)
                if items.isEmpty {
                    Text("None yet.").foregroundStyle(.secondary)
                }
                ForEach(Array(items)) { i in
                    VStack(alignment: .leading, spacing: 3) {
                        HStack(spacing: 6) {
                            Circle().fill(GraphColors.edge(edgeKind(i.type))).frame(width: 8, height: 8)
                            Text("\(model.agentName(i.src)) → \(model.agentName(i.dst))").font(.callout.weight(.semibold))
                            Text(label(i.type)).font(.caption).foregroundStyle(.secondary)
                            Spacer()
                            if let b = i.scoreBefore {
                                Text(i.scoreAfter.map { String(format: "%.2f → %.2f", b, $0) } ?? String(format: "%.2f →", b))
                                    .font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                            }
                        }
                        if let t = i.text, !t.isEmpty {
                            Text(t).font(.callout).lineLimit(4).textSelection(.enabled)
                        }
                        if let r = i.reply, !r.isEmpty {
                            Text(r).font(.callout).foregroundStyle(.secondary).lineLimit(5).textSelection(.enabled)
                                .padding(.leading, 12)
                        }
                    }
                }
            }
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }

    private func edgeKind(_ type: String) -> String { type == "plan_critique" ? EdgeKind.planCritique.rawValue : type }

    private func label(_ type: String) -> String {
        switch type {
        case "critique": return "critique"
        case "plan_critique": return "plan review"
        case "consult": return "question"
        case "hire": return "hire"
        default: return type
        }
    }
}

// MARK: - Knowledge graph

struct KnowledgeGraphView: View {
    @Environment(AppModel.self) private var model
    var state: RunState
    @State private var selected: String?

    var body: some View {
        let graph = GraphBuilder.knowledge(facts: state.facts, links: state.factLinks)
        let conflicts = GraphBuilder.contradictions(facts: state.facts, links: state.factLinks)
        VStack(spacing: 0) {
            if graph.isEmpty {
                ContentUnavailableView("No facts yet", systemImage: "circle.hexagongrid",
                                       description: Text("Decisions, numbers, assumptions, findings and risks the agents record appear here, linked to each other."))
            } else {
                FlowLayout(spacing: 12, lineSpacing: 6) {
                    ForEach(GraphColors.factTypes, id: \.0) { t in
                        LegendItem(color: GraphColors.fact(t.0), text: t.1, dot: true)
                    }
                    ForEach(GraphColors.relationNames, id: \.0) { r in
                        LegendItem(color: GraphColors.edge(r.0), text: r.1, dashed: GraphColors.dashed(r.0))
                    }
                }
                .padding(.horizontal, 16).padding(.top, 10)
                GraphCanvas(graph: graph, nodeColor: { GraphColors.fact($0.group) }, nodeSymbol: { n in
                    state.facts.first { $0.id == n.id }?.symbolName
                }, labelWidth: 110, selected: $selected)
                    .frame(minHeight: 340)
                Divider()
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 10) {
                        if !conflicts.isEmpty {
                            Label("\(conflicts.count) contradiction\(conflicts.count == 1 ? "" : "s") for the founders to resolve",
                                  systemImage: "exclamationmark.triangle.fill")
                                .font(.headline).foregroundStyle(GraphColors.edge("contradicts"))
                            ForEach(Array(conflicts.enumerated()), id: \.offset) { _, pair in
                                VStack(alignment: .leading, spacing: 2) {
                                    Text("\(model.agentName(pair.0.agent)): \(pair.0.subject) — \(pair.0.claim)").font(.callout)
                                    Text("contradicts \(model.agentName(pair.1.agent)): \(pair.1.subject) — \(pair.1.claim)")
                                        .font(.callout).foregroundStyle(.secondary)
                                }
                            }
                            Divider()
                        }
                        let shown = state.facts.filter { f in
                            selected == nil || f.id == selected
                                || state.factLinks.contains { ($0.src == selected && $0.dst == f.id) || ($0.dst == selected && $0.src == f.id) }
                        }
                        ForEach(shown.reversed()) { f in
                            HStack(alignment: .firstTextBaseline, spacing: 8) {
                                Image(systemName: f.symbolName).foregroundStyle(GraphColors.fact(f.type))
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(f.subject).font(.callout.weight(.semibold))
                                    Text(f.claim).font(.callout).textSelection(.enabled)
                                    Text([model.agentName(f.agent), f.source].compactMap { $0 }.joined(separator: " · "))
                                        .font(.caption).foregroundStyle(.secondary).lineLimit(1)
                                }
                            }
                        }
                    }
                    .padding(16)
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
                .frame(height: 210)
            }
        }
    }
}
