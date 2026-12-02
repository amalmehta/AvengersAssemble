import Foundation
#if canImport(AppKit)
import AppKit
#endif

// MARK: - Kinds

public enum KindFamily: String, Sendable, CaseIterable, Codable {
    case business, design, engineering, science, operations, other

    public var displayName: String {
        switch self {
        case .business: return "Business"
        case .design: return "Design"
        case .engineering: return "Engineering"
        case .science: return "Science"
        case .operations: return "Operations"
        case .other: return "Other"
        }
    }
}

public enum KindCatalog {
    /// Kinds in display order, grouped by family.
    public static let defaults: [KindInfo] = [
        KindInfo(id: "strategy", name: "Strategy", family: .business),
        KindInfo(id: "marketing", name: "Marketing", family: .business),
        KindInfo(id: "product", name: "Product", family: .business),
        KindInfo(id: "design", name: "Design", family: .design),
        KindInfo(id: "software", name: "Software", family: .engineering),
        KindInfo(id: "hardware", name: "Hardware", family: .engineering),
        KindInfo(id: "robotics", name: "Robotics", family: .engineering),
        KindInfo(id: "research", name: "Research", family: .science),
        KindInfo(id: "ai", name: "AI", family: .science),
        KindInfo(id: "math", name: "Math", family: .science),
        KindInfo(id: "physics", name: "Physics", family: .science),
        KindInfo(id: "operations", name: "Operations", family: .operations),
    ]

    public static func info(_ id: String) -> KindInfo? { defaults.first { $0.id == id } }

    public static func displayName(_ id: String) -> String {
        info(id)?.name ?? Naming.humanize(id)
    }

    public static func family(of id: String) -> KindFamily {
        info(id)?.family ?? .other
    }

    /// Sort key: family order, then catalog order, then name.
    public static func order(_ id: String) -> Int {
        defaults.firstIndex { $0.id == id } ?? 1000
    }
}

// MARK: - Colour

public struct RGB: Equatable, Sendable {
    public var r: Double, g: Double, b: Double

    public init(r: Double, g: Double, b: Double) { self.r = r; self.g = g; self.b = b }

    public init(hex: UInt32) {
        r = Double((hex >> 16) & 0xFF) / 255
        g = Double((hex >> 8) & 0xFF) / 255
        b = Double(hex & 0xFF) / 255
    }

    /// Hue in degrees (0..<360), saturation and brightness in 0...1.
    public var hsb: (hue: Double, saturation: Double, brightness: Double) {
        let mx = max(r, g, b), mn = min(r, g, b), d = mx - mn
        var h = 0.0
        if d > 0 {
            if mx == r { h = 60 * ((g - b) / d).truncatingRemainder(dividingBy: 6) }
            else if mx == g { h = 60 * ((b - r) / d + 2) }
            else { h = 60 * ((r - g) / d + 4) }
        }
        if h < 0 { h += 360 }
        return (h, mx == 0 ? 0 : d / mx, mx)
    }

    /// Relative luminance (WCAG).
    public var luminance: Double {
        func lin(_ c: Double) -> Double { c <= 0.03928 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4) }
        return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    }

    public func distance(to o: RGB) -> Double {
        ((r - o.r) * (r - o.r) + (g - o.g) * (g - o.g) + (b - o.b) * (b - o.b)).squareRoot()
    }

    public static func hueDistance(_ a: Double, _ b: Double) -> Double {
        let d = abs(a - b).truncatingRemainder(dividingBy: 360)
        return min(d, 360 - d)
    }
}

public struct KindSwatch: Equatable, Sendable {
    /// Tuned for light appearance: dark enough to read as text on a light background.
    public var light: RGB
    /// Tuned for dark appearance: bright enough to read as text on a dark background.
    public var dark: RGB
}

/// Colours for task kinds. Related kinds share a hue family:
/// business = warm (red-orange, orange, amber), engineering = greens (green, olive-lime, mint),
/// science = blues/purples (sky, blue, indigo, purple), design = magenta, operations = rose.
public enum KindPalette {
    public static let swatches: [String: KindSwatch] = [
        // Business: warm
        "strategy":  KindSwatch(light: RGB(hex: 0xD63C1E), dark: RGB(hex: 0xFF7058)), // red-orange
        "marketing": KindSwatch(light: RGB(hex: 0xE8730C), dark: RGB(hex: 0xFF9036)), // orange
        "product":   KindSwatch(light: RGB(hex: 0xB58600), dark: RGB(hex: 0xF2CC3D)), // amber
        // Engineering: greens
        "software":  KindSwatch(light: RGB(hex: 0x2B9348), dark: RGB(hex: 0x5AD27A)), // green
        "hardware":  KindSwatch(light: RGB(hex: 0x7A9612), dark: RGB(hex: 0xB8D94A)), // olive-lime
        "robotics":  KindSwatch(light: RGB(hex: 0x0E9F86), dark: RGB(hex: 0x4FD8BE)), // mint / teal-green
        // Science: blues and purples
        "research":  KindSwatch(light: RGB(hex: 0x1A8FD0), dark: RGB(hex: 0x5BC0F5)), // sky
        "ai":        KindSwatch(light: RGB(hex: 0x2F64E0), dark: RGB(hex: 0x6F9BFF)), // blue
        "math":      KindSwatch(light: RGB(hex: 0x5A46D6), dark: RGB(hex: 0x9A8CFF)), // indigo
        "physics":   KindSwatch(light: RGB(hex: 0x9A3BC9), dark: RGB(hex: 0xCB86F0)), // purple
        // Design: magenta
        "design":    KindSwatch(light: RGB(hex: 0xB82A9E), dark: RGB(hex: 0xEE7FDB)),
        // Operations: rose, next to business's warm reds
        "operations": KindSwatch(light: RGB(hex: 0xC21F56), dark: RGB(hex: 0xFF6F9A)),
    ]

    public static let neutral = KindSwatch(light: RGB(hex: 0x6E6E73), dark: RGB(hex: 0xA1A1A6))

    /// The hue range (degrees) every member of a family falls into. Families don't overlap.
    public static let familyHueRanges: [KindFamily: ClosedRange<Double>] = [
        .business: 0...50,
        .engineering: 65...180,
        .science: 190...290,
        .design: 298...325,
        .operations: 335...355,
    ]

    /// Fallback colour for an unknown kind that still belongs to a known family.
    static let familyFallback: [KindFamily: String] = [
        .business: "marketing", .engineering: "software", .science: "ai", .design: "design",
        .operations: "operations",
    ]

    public static func swatch(for kind: String, family: KindFamily? = nil) -> KindSwatch {
        if let s = swatches[kind] { return s }
        let fam = family ?? KindCatalog.family(of: kind)
        if let fallback = familyFallback[fam], let s = swatches[fallback] { return s }
        return neutral
    }

    #if canImport(AppKit)
    /// A dynamic NSColor that switches between the tuned light and dark values.
    public static func nsColor(for kind: String, family: KindFamily? = nil) -> NSColor {
        let s = swatch(for: kind, family: family)
        return NSColor(name: NSColor.Name("AvengersKind.\(kind)")) { appearance in
            let isDark = appearance.bestMatch(from: [.darkAqua, .aqua, .vibrantDark, .vibrantLight]) == .darkAqua
                || appearance.bestMatch(from: [.darkAqua, .aqua, .vibrantDark, .vibrantLight]) == .vibrantDark
            let c = isDark ? s.dark : s.light
            return NSColor(srgbRed: c.r, green: c.g, blue: c.b, alpha: 1)
        }
    }
    #endif
}

// MARK: - Domains

/// Fields of expertise (neuroscience, physics…) that domain experts cover. Drawn as outlined chips with a
/// group symbol, so they read as a different kind of tag from task kinds. Related fields share a hue family:
/// life sciences = greens, physical sciences = blues, formal sciences = violets.
public enum DomainGroup: String, Sendable, CaseIterable, Codable {
    case life, physical, formal, other

    public var displayName: String {
        switch self {
        case .life: return "Life sciences"
        case .physical: return "Physical sciences"
        case .formal: return "Formal sciences"
        case .other: return "Other"
        }
    }

    public var symbolName: String {
        switch self {
        case .life: return "leaf"
        case .physical: return "atom"
        case .formal: return "function"
        case .other: return "graduationcap"
        }
    }
}

public enum DomainCatalog {
    public struct Entry: Sendable, Hashable { public var id: String; public var name: String; public var group: DomainGroup }

    public static let defaults: [Entry] = [
        Entry(id: "neuroscience", name: "Neuroscience", group: .life),
        Entry(id: "biology", name: "Biology", group: .life),
        Entry(id: "medicine", name: "Medicine", group: .life),
        Entry(id: "physics", name: "Physics", group: .physical),
        Entry(id: "chemistry", name: "Chemistry", group: .physical),
        Entry(id: "materials", name: "Materials", group: .physical),
        Entry(id: "energy", name: "Energy", group: .physical),
        Entry(id: "mathematics", name: "Mathematics", group: .formal),
        Entry(id: "ai", name: "AI", group: .formal),
    ]

    public static func group(of id: String, hired: [String: DomainGroup] = [:]) -> DomainGroup {
        defaults.first { $0.id == id }?.group ?? hired[id] ?? .other
    }

    public static func displayName(_ id: String) -> String {
        if let e = defaults.first(where: { $0.id == id }) { return e.name }
        return id.split(separator: " ").map { $0.prefix(1).uppercased() + $0.dropFirst() }.joined(separator: " ")
    }
}

public enum DomainPalette {
    /// Hue ranges per group. Separate from each other; they may share hues with kind families because domain
    /// chips are outlined and carry a symbol.
    public static let groupHueRanges: [DomainGroup: ClosedRange<Double>] = [
        .life: 115...175, .physical: 190...250, .formal: 255...295,
    ]

    public static let swatches: [String: KindSwatch] = [
        "neuroscience": swatch(hue: 120), "biology": swatch(hue: 145), "medicine": swatch(hue: 168),
        "physics": swatch(hue: 196), "chemistry": swatch(hue: 214), "materials": swatch(hue: 230),
        "energy": swatch(hue: 246),
        "mathematics": swatch(hue: 262), "ai": swatch(hue: 284),
    ]

    static let groupFallback: [DomainGroup: KindSwatch] = [
        .life: swatch(hue: 156), .physical: swatch(hue: 222), .formal: swatch(hue: 272),
    ]

    public static func swatch(for domain: String, group: DomainGroup? = nil) -> KindSwatch {
        if let s = swatches[domain] { return s }
        return groupFallback[group ?? DomainCatalog.group(of: domain)] ?? KindPalette.neutral
    }

    static func swatch(hue: Double) -> KindSwatch {
        KindSwatch(light: RGB(hue: hue, saturation: 0.85, brightness: 0.58),
                   dark: RGB(hue: hue, saturation: 0.42, brightness: 1.0))
    }

    #if canImport(AppKit)
    public static func nsColor(for domain: String, group: DomainGroup? = nil) -> NSColor {
        let s = swatch(for: domain, group: group)
        return NSColor(name: NSColor.Name("AvengersDomain.\(domain)")) { appearance in
            let isDark = [.darkAqua, .vibrantDark].contains(appearance.bestMatch(from: [.darkAqua, .aqua, .vibrantDark, .vibrantLight]))
            let c = isDark ? s.dark : s.light
            return NSColor(srgbRed: c.r, green: c.g, blue: c.b, alpha: 1)
        }
    }
    #endif
}

extension RGB {
    /// From hue in degrees and saturation/brightness in 0...1.
    public init(hue: Double, saturation s: Double, brightness v: Double) {
        let h = (hue.truncatingRemainder(dividingBy: 360) + 360).truncatingRemainder(dividingBy: 360) / 60
        let c = v * s, x = c * (1 - abs(h.truncatingRemainder(dividingBy: 2) - 1)), m = v - c
        let (r1, g1, b1): (Double, Double, Double)
        switch Int(h) {
        case 0: (r1, g1, b1) = (c, x, 0)
        case 1: (r1, g1, b1) = (x, c, 0)
        case 2: (r1, g1, b1) = (0, c, x)
        case 3: (r1, g1, b1) = (0, x, c)
        case 4: (r1, g1, b1) = (x, 0, c)
        default: (r1, g1, b1) = (c, 0, x)
        }
        self.init(r: r1 + m, g: g1 + m, b: b1 + m)
    }
}
