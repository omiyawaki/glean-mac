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
}

