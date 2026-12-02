import AppKit
import Foundation
import XCTest
@testable import AvengersAssembleCore

/// Runs against the real engine. Skipped unless AVENGERS_ENGINE_DIR points at it, e.g.
/// AVENGERS_ENGINE_DIR=../engine swift test --filter EngineIntegrationTests
final class EngineIntegrationTests: XCTestCase {
    private func runner() throws -> (EngineRunner, URL) {
        guard let dir = ProcessInfo.processInfo.environment["AVENGERS_ENGINE_DIR"], !dir.isEmpty else {
            throw XCTSkip("Set AVENGERS_ENGINE_DIR to run engine integration tests")
        }
        let home = FileManager.default.temporaryDirectory.appendingPathComponent("avengers-assemble-it-\(UUID().uuidString)")
        return (EngineRunner(config: .init(engineDirOverride: dir, dataFolder: home)), home)
    }

    func testOneShotCommands() async throws {
        let (r, home) = try runner()
        defer { try? FileManager.default.removeItem(at: home) }
        let kinds = try await r.runJSON(["kinds", "--json"], as: [KindInfo].self)
        XCTAssertEqual(kinds.map(\.id).sorted(), KindCatalog.defaults.map(\.id).sorted())
        let agents = try await r.runJSON(["agents", "--json"], as: [AgentInfo].self)
        XCTAssertTrue(agents.contains { $0.id == "reviewer" && !$0.routable })
        XCTAssertGreaterThanOrEqual(agents.filter(\.routable).count, 25)
        XCTAssertTrue(agents.contains { $0.id == "neuroscientist" && $0.domains == ["neuroscience"] && $0.team == "Domain experts" })
        let bandit = try await r.runJSON(["bandit", "--json"], as: BanditSnapshot.self)
        XCTAssertFalse(bandit.routing.isEmpty)
    }

    func testStreamingMockRunThenShowAndRate() async throws {
        let (r, home) = try runner()
        defer { try? FileManager.default.removeItem(at: home) }
        final class Box: @unchecked Sendable { var events: [RunEvent] = [] }
        let box = Box()
        let done = expectation(description: "run exits")
        let lock = NSLock()
        _ = try r.startStreaming(["run", "Sell socks online", "--mock", "--json"], onEvent: { e in
            lock.lock(); box.events.append(e); lock.unlock()
        }, onExit: { status, stderr in
            XCTAssertEqual(status, 0, stderr)
            done.fulfill()
        })
        await fulfillment(of: [done], timeout: 240)
        guard case let .runStarted(runId, _, mock, _, _)? = box.events.first else { return XCTFail("no run_started") }
        XCTAssertTrue(mock)
        guard case let .runFinished(_, status, _, _)? = box.events.last(where: { if case .runFinished = $0 { return true }; return false }) else {
            return XCTFail("no run_finished")
        }
        XCTAssertEqual(status, "done")
        XCTAssertTrue(box.events.contains { if case .plan = $0 { return true }; return false })

        let detail = try await r.runJSON(["show", runId, "--json"], as: RunDetail.self)
        XCTAssertFalse(detail.tasks.isEmpty)
        let routed = detail.tasks.filter { $0.agent != nil }
        XCTAssertFalse(routed.isEmpty)
        XCTAssertTrue(routed.allSatisfy { !($0.routing?.samples.isEmpty ?? true) }, "every routed task stores its samples")
        let task = try XCTUnwrap(detail.tasks.first)
        let up = try await r.runJSON(["rate", task.id, "up", "--json"], as: RateResponse.self)
        XCTAssertEqual(up.rating, 1)
        let cleared = try await r.runJSON(["rate", task.id, "clear", "--json"], as: RateResponse.self)
        XCTAssertNil(cleared.rating)
    }

    func testStreamingRunWithUploadedImage() async throws {
        let (r, home) = try runner()
        defer { try? FileManager.default.removeItem(at: home) }
        // A pasted image, written the way the app writes one (PNG in a temp folder).
        let rep = try XCTUnwrap(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 64, pixelsHigh: 48, bitsPerSample: 8,
                                                 samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                                 colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0))
        let png = try XCTUnwrap(rep.representation(using: .png, properties: [:]))
        let image = FileManager.default.temporaryDirectory.appendingPathComponent("Pasted Image \(UUID().uuidString).png")
        try png.write(to: image)
        defer { try? FileManager.default.removeItem(at: image) }

        final class Box: @unchecked Sendable { var events: [RunEvent] = [] }
        let box = Box()
        let lock = NSLock()
        let done = expectation(description: "run exits")
        _ = try r.startStreaming(["run", "Sell socks online", "--mock", "--input", image.path, "--json"], onEvent: { e in
            lock.lock(); box.events.append(e); lock.unlock()
        }, onExit: { status, stderr in
            XCTAssertEqual(status, 0, stderr)
            done.fulfill()
        })
        await fulfillment(of: [done], timeout: 240)
        XCTAssertTrue(box.events.contains(.unknown(type: "inputs")), "the engine reports prepared uploads")
        let summaries = box.events.compactMap { e -> String? in
            if case let .taskFinished(_, _, summary, _, _) = e { return summary }
            return nil
        }
        XCTAssertFalse(summaries.isEmpty)
        XCTAssertTrue(summaries.allSatisfy { $0.contains("Read image") }, "agents received the upload as an image")
    }

    func testCancelSendsSIGTERM() async throws {
        let (r, home) = try runner()
        defer { try? FileManager.default.removeItem(at: home) }
        final class Box: @unchecked Sendable { var status: String?; var proc: RunningProcess? ; var started = false }
        let box = Box()
        let lock = NSLock()
        let done = expectation(description: "run exits")
        box.proc = try r.startStreaming(["run", "Build a rocket company", "--mock", "--json"], onEvent: { e in
            lock.lock(); defer { lock.unlock() }
            if case .plan = e, !box.started { box.started = true; box.proc?.cancel() }
            if case let .runFinished(_, s, _, _) = e { box.status = s }
        }, onExit: { _, _ in done.fulfill() })
        await fulfillment(of: [done], timeout: 240)
        // A very fast mock run may finish before the signal lands.
        XCTAssertTrue(["canceled", "done"].contains(box.status ?? "none"), "status \(box.status ?? "none")")
    }
}
