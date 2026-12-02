import AvengersAssembleCore
import SwiftUI

struct TeamView: View {
    @Environment(AppModel.self) private var model

    private let columns = [GridItem(.adaptive(minimum: 300, maximum: 520), spacing: 14, alignment: .top)]

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                HStack(alignment: .firstTextBaseline) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Team").font(.largeTitle.weight(.bold))
                        Text("\(model.agents.filter(\.routable).count) world-class experts, organised like a 10–50 person company. The bandits route each task to one of them; each is a YAML file you can edit.")
                            .font(.title3).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button { model.openAgentsFolder() } label: {
                        Label("Open Agents Folder", systemImage: "folder")
                    }
                    .controlSize(.large)
                }

                if model.agents.isEmpty {
                    emptyState
                } else {
                    ForEach(teams, id: \.name) { team in
                        VStack(alignment: .leading, spacing: 10) {
                            HStack(alignment: .firstTextBaseline, spacing: 8) {
                                Text(team.name).font(.title2.weight(.semibold))
                                Text("\(team.agents.count)").font(.title3.monospacedDigit()).foregroundStyle(.secondary)
                                Text(blurb(team.name)).font(.callout).foregroundStyle(.secondary)
                            }
                            LazyVGrid(columns: columns, alignment: .leading, spacing: 14) {
                                ForEach(team.agents) { AgentCard(agent: $0) }
                            }
                        }
                    }
                }
            }
            .padding(.horizontal, 28)
            .padding(.vertical, 24)
        }
    }

    private var teams: [(name: String, agents: [AgentInfo])] {
        var order: [String] = []
        var groups: [String: [AgentInfo]] = [:]
        for a in model.agents {
            let t = a.id == "reviewer" ? "Review" : (a.team.isEmpty ? "Other" : a.team)
            if groups[t] == nil { order.append(t) }
            groups[t, default: []].append(a)
        }
        return order.map { ($0, groups[$0]!) }
    }

    private func blurb(_ team: String) -> String {
        switch team {
        case "Founders": return "Plan the work, critique the plan, hire."
        case "Go-to-market": return "Customers, positioning, sales, product."
        case "Design": return "Software and physical product design."
        case "Engineering": return "Software, robotics, mechanical, electrical, firmware."
        case "Research": return "Cross-domain research, AI and data."
        case "Domain experts": return "Deep in one field; lead on tasks in it."
        case "Operations": return "Operators: hiring, finance, supply chain."
        case "Hired experts": return "Hired by the founders for a domain nobody covered."
        case "Review": return "Scores every result; not routed."
        default: return ""
        }
    }

    private var emptyState: some View {
        VStack(spacing: 10) {
            if model.isRefreshing { ProgressView() }
            Text(model.isRefreshing ? "Loading the team…" : "No agents yet. They're created the first time the engine runs.")
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, minHeight: 240)
    }
}

struct AgentCard: View {
    @Environment(AppModel.self) private var model
    var agent: AgentInfo

    var body: some View {
        let accent: Color = agent.skills.first.map { Color.kind($0, family: model.kindFamily($0)) } ?? .secondary
        Card {
            VStack(alignment: .leading, spacing: 12) {
                HStack(spacing: 12) {
                    Image(systemName: Naming.agentSymbol(agent.id))
                        .font(.title2)
                        .foregroundStyle(accent)
                        .frame(width: 44, height: 44)
                        .background(RoundedRectangle(cornerRadius: 11, style: .continuous).fill(accent.opacity(0.14)))
                    VStack(alignment: .leading, spacing: 2) {
                        HStack(spacing: 6) {
                            Text(agent.name).font(.headline)
                            if agent.hired { Pill(text: "Hired", systemImage: "person.badge.plus", tint: .teal) }
                        }
                        if !agent.routable {
                            Text(agent.id == "reviewer" ? "Judge · not routed" : "Planner · not routed")
                                .font(.caption).foregroundStyle(.secondary)
                        } else {
                            Text("\(agent.skills.count) skills · \(agent.variants.count) model variants")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    Spacer()
                }
                Text(agent.role)
                    .font(.callout)
                    .foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(minHeight: 34, alignment: .topLeading)
                if !agent.skills.isEmpty || !agent.domains.isEmpty {
                    FlowLayout(spacing: 6, lineSpacing: 6) {
                        ForEach(agent.domains, id: \.self) { DomainChip(domain: $0, compact: true) }
                        ForEach(agent.skills, id: \.self) { KindChip(kind: $0, compact: true) }
                    }
                }
                if !agent.variants.isEmpty {
                    HStack(spacing: 6) {
                        ForEach(agent.variants, id: \.self) { Pill(text: Naming.variantName($0), systemImage: "cpu") }
                    }
                }
            }
        }
    }
}
