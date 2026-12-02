import Foundation

// MARK: - The run's knowledge graph

/// A decision, number, assumption, finding or risk an agent recorded for the rest of the team.
public struct Fact: Decodable, Identifiable, Hashable, Sendable {
    public var id: String
    public var taskId: String?
    public var agent: String?
    public var type: String
    public var subject: String
    public var claim: String
    public var source: String?

    public init(id: String, taskId: String? = nil, agent: String? = nil, type: String, subject: String, claim: String,
                source: String? = nil) {
        self.id = id; self.taskId = taskId; self.agent = agent; self.type = type
        self.subject = subject; self.claim = claim; self.source = source
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: AnyKey.self)
        guard let id = c.string("id") else {
            throw DecodingError.keyNotFound(AnyKey("id"), .init(codingPath: c.codingPath, debugDescription: "Fact has no id"))
        }
        self.init(id: id, taskId: c.string("task_id"), agent: c.string("agent"), type: c.string("type") ?? "finding",
                  subject: c.string("subject") ?? "", claim: c.string("claim") ?? "", source: c.string("source"))
    }

    public static func from(_ o: Any?) -> Fact? {
        guard let o, let d = try? JSONSerialization.data(withJSONObject: o) else { return nil }
        return try? JSONDecoder().decode(Fact.self, from: d)
    }

    public var symbolName: String {
        switch type {
        case "decision": return "checkmark.diamond"
        case "number": return "number"
        case "assumption": return "questionmark.diamond"
        case "risk": return "exclamationmark.triangle"
        default: return "lightbulb"
        }
    }
}

public struct FactLink: Decodable, Hashable, Sendable {
    public var src: String
    public var dst: String
    public var relation: String

    public init(src: String, dst: String, relation: String) { self.src = src; self.dst = dst; self.relation = relation }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: AnyKey.self)
        self.init(src: c.string("src") ?? "", dst: c.string("dst") ?? "", relation: c.string("relation") ?? "supports")
    }

    public static func list(_ o: Any?) -> [FactLink] {
        ((o as? [Any]) ?? []).compactMap { item in
            guard let d = try? JSONSerialization.data(withJSONObject: item) else { return nil }
            return try? JSONDecoder().decode(FactLink.self, from: d)
        }
    }
}

// MARK: - The team graph

/// One exchange between agents: a critique, a consultation, a hire, or a co-founder's review of the plan.
public struct Interaction: Decodable, Identifiable, Hashable, Sendable {
    public var id: String
    public var taskId: String?
    public var type: String
    public var src: String
    public var dst: String
    public var text: String?
    public var reply: String?
    public var scoreBefore: Double?
    public var scoreAfter: Double?

    public init(id: String, taskId: String? = nil, type: String, src: String, dst: String, text: String? = nil,
                reply: String? = nil, scoreBefore: Double? = nil, scoreAfter: Double? = nil) {
        self.id = id; self.taskId = taskId; self.type = type; self.src = src; self.dst = dst
        self.text = text; self.reply = reply; self.scoreBefore = scoreBefore; self.scoreAfter = scoreAfter
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: AnyKey.self)
        self.init(id: c.string("id") ?? UUID().uuidString, taskId: c.string("task_id"), type: c.string("type") ?? "",
                  src: c.string("src") ?? "", dst: c.string("dst") ?? "", text: c.string("text"),
                  reply: c.string("reply"), scoreBefore: c.double("score_before"), scoreAfter: c.double("score_after"))
    }
}

public enum EdgeKind: String, Sendable, CaseIterable {
    case handoff, critique, consult, spawn, hire, planCritique

    public var displayName: String {
        switch self {
        case .handoff: return "Hands work to"
        case .critique: return "Critiques"
        case .consult: return "Asks"
        case .spawn: return "Adds a task for"
        case .hire: return "Hires"
        case .planCritique: return "Reviews the plan of"
        }
    }
}

public struct GraphNode: Identifiable, Hashable, Sendable {
    public var id: String
    public var label: String
    public var group: String
    /// Laid out on a unit square (0...1, 0...1); views scale it.
    public var x: Double = 0.5
    public var y: Double = 0.5
    public var weight: Int = 0
}

public struct GraphEdge: Identifiable, Hashable, Sendable {
    public var src: String
    public var dst: String
    public var kind: String
    public var count: Int
    public var id: String { "\(src)>\(dst)>\(kind)" }
}

public struct Graph: Sendable {
    public var nodes: [GraphNode]
    public var edges: [GraphEdge]
    public var isEmpty: Bool { nodes.isEmpty }

    public func node(_ id: String) -> GraphNode? { nodes.first { $0.id == id } }
}

public enum GraphBuilder {
    /// Who worked with whom in a run. Nodes are agents (grouped by team); edges are hand-offs along task
    /// dependencies, critiques, consultations, tasks one agent added for another, hires and plan reviews.
    public static func team(tasks: [AvengersTask], interactions: [Interaction], agents: [AgentInfo]) -> Graph {
        var counts: [String: (src: String, dst: String, kind: String, n: Int)] = [:]
        func add(_ s: String?, _ d: String?, _ k: EdgeKind) {
            guard let s, let d, !s.isEmpty, !d.isEmpty, s != d else { return }
            let key = "\(s)>\(d)>\(k.rawValue)"
            counts[key, default: (s, d, k.rawValue, 0)].n += 1
        }
        let byId = Dictionary(tasks.map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
        for t in tasks {
            for dep in t.dependsOn where t.spawnedBy != dep { add(byId[dep]?.agent, t.agent, .handoff) }
            if let parent = t.spawnedBy { add(byId[parent]?.agent, t.agent, .spawn) }
        }
        for i in interactions {
            switch i.type {
            case "critique": add(i.src, i.dst, .critique)
            case "consult": add(i.src, i.dst, .consult)
            case "hire": add(i.src, i.dst, .hire)
            case "plan_critique": add(i.src, i.dst, .planCritique)
            default: break
            }
        }
        var ids = Set(tasks.compactMap(\.agent))
        for e in counts.values { ids.insert(e.src); ids.insert(e.dst) }
        let info = Dictionary(agents.map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
        var nodes = ids.map { id in
            GraphNode(id: id, label: info[id]?.name ?? Naming.defaultAgentName(id), group: info[id]?.team ?? "",
                      weight: tasks.filter { $0.agent == id }.count)
        }
        nodes.sort { a, b in
            let ga = Naming.teamOrder.firstIndex(of: a.group) ?? 900, gb = Naming.teamOrder.firstIndex(of: b.group) ?? 900
            if ga != gb { return ga < gb }
            let ia = Naming.agentOrder.firstIndex(of: a.id) ?? 999, ib = Naming.agentOrder.firstIndex(of: b.id) ?? 999
            return ia != ib ? ia < ib : a.label < b.label
        }
        let edges = counts.values.map { GraphEdge(src: $0.src, dst: $0.dst, kind: $0.kind, count: $0.n) }
            .sorted { $0.id < $1.id }
        return Graph(nodes: circle(nodes), edges: edges)
    }

    /// The facts agents recorded, linked by supports / contradicts / refines / depends_on.
    public static func knowledge(facts: [Fact], links: [FactLink]) -> Graph {
        let order = ["decision", "number", "assumption", "finding", "risk"]
        var nodes = facts.map { f in
            GraphNode(id: f.id, label: f.subject, group: f.type,
                      weight: links.filter { $0.src == f.id || $0.dst == f.id }.count)
        }
        nodes.sort { (order.firstIndex(of: $0.group) ?? 9, $0.id) < (order.firstIndex(of: $1.group) ?? 9, $1.id) }
        let known = Set(facts.map(\.id))
        let edges = links.filter { known.contains($0.src) && known.contains($0.dst) }
            .map { GraphEdge(src: $0.src, dst: $0.dst, kind: $0.relation, count: 1) }
        return Graph(nodes: circle(nodes), edges: edges)
    }

    /// Places nodes on a circle in the given order, so groups sit together as arcs. Deterministic, so the
    /// picture doesn't jump as a live run adds nodes in the same order.
    public static func circle(_ nodes: [GraphNode]) -> [GraphNode] {
        guard nodes.count > 1 else { return nodes.map { var n = $0; n.x = 0.5; n.y = 0.5; return n } }
        return nodes.enumerated().map { i, n in
            var n = n
            let a = 2 * Double.pi * Double(i) / Double(nodes.count) - Double.pi / 2
            n.x = 0.5 + 0.42 * cos(a)
            n.y = 0.5 + 0.42 * sin(a)
            return n
        }
    }

    /// Facts that another fact contradicts: the open disagreements in a run.
    public static func contradictions(facts: [Fact], links: [FactLink]) -> [(Fact, Fact)] {
        let byId = Dictionary(facts.map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
        return links.filter { $0.relation == "contradicts" }.compactMap { l in
            guard let a = byId[l.src], let b = byId[l.dst] else { return nil }
            return (a, b)
        }
    }
}
