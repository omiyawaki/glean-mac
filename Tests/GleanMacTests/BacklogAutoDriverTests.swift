import XCTest
@testable import GleanMac

final class BacklogAutoAttemptLedgerTests: XCTestCase {
    func testAllowsRetryAfterCooldownExpires() {
        var ledger = BacklogAutoAttemptLedger(cooldown: 30 * 60)
        let firstAttempt = Date(timeIntervalSince1970: 100)
        let entryID = "10.1029/2026GL121816"

        XCTAssertTrue(ledger.shouldAttempt(entryID: entryID, now: firstAttempt))

        ledger.markAttempted(entryID: entryID, at: firstAttempt)

        XCTAssertFalse(
            ledger.shouldAttempt(entryID: entryID,
                                 now: firstAttempt.addingTimeInterval(30 * 60 - 1))
        )
        XCTAssertTrue(
            ledger.shouldAttempt(entryID: entryID,
                                 now: firstAttempt.addingTimeInterval(30 * 60))
        )
    }

    func testInteractiveAutoDriverStandsDownWhenHeadlessSiblingIsRunning() {
        XCTAssertFalse(BacklogAutoDriver.isEnabled(
            isBackground: false,
            userDefaultEnabled: true,
            headlessSiblingIsRunning: true
        ))
    }

    func testInteractiveAutoDriverCanRunWhenOptedInAndHeadlessSiblingIsAbsent() {
        XCTAssertTrue(BacklogAutoDriver.isEnabled(
            isBackground: false,
            userDefaultEnabled: true,
            headlessSiblingIsRunning: false
        ))
    }

    func testBackgroundAutoDriverRunsEvenWhenHeadlessSiblingIsDetected() {
        XCTAssertTrue(BacklogAutoDriver.isEnabled(
            isBackground: true,
            userDefaultEnabled: false,
            headlessSiblingIsRunning: true
        ))
    }

    func testInteractiveAutoDriverDoesNotTickWhileAppIsActive() {
        XCTAssertFalse(BacklogAutoDriver.shouldTick(
            isBackground: false,
            sidebarSelection: .backlog,
            headlessSiblingIsRunning: false,
            appIsActive: true
        ))
    }

    func testInteractiveAutoDriverDoesNotTickWhenHeadlessSiblingStartsLater() {
        XCTAssertFalse(BacklogAutoDriver.shouldTick(
            isBackground: false,
            sidebarSelection: .backlog,
            headlessSiblingIsRunning: true,
            appIsActive: false
        ))
    }

    func testInteractiveAutoDriverCanTickWhenOptedInAppInactiveAndBacklogVisible() {
        XCTAssertTrue(BacklogAutoDriver.shouldTick(
            isBackground: false,
            sidebarSelection: .backlog,
            headlessSiblingIsRunning: false,
            appIsActive: false
        ))
    }

    func testBackgroundAutoDriverCanTickRegardlessOfForegroundState() {
        XCTAssertTrue(BacklogAutoDriver.shouldTick(
            isBackground: true,
            sidebarSelection: nil,
            headlessSiblingIsRunning: true,
            appIsActive: true
        ))
    }
}
