import XCTest
@testable import GleanMac

final class GleanWebDataStoreTests: XCTestCase {
    func testSharedIdentifierIsStableAcrossForegroundAndHeadlessBundles() {
        XCTAssertEqual(
            GleanWebDataStore.identifier(
                forBundleIdentifier: "com.miyawaki.glean-mac"
            ),
            GleanWebDataStore.identifier(
                forBundleIdentifier: "com.miyawaki.glean-mac.headless"
            )
        )
    }

    func testMigrationFlagIsScopedToBundleIdentifier() {
        XCTAssertEqual(
            GleanWebDataStore.migrationFlagKey(
                forBundleIdentifier: "com.miyawaki.glean-mac"
            ),
            "GleanSharedWebDataStoreMigratedDefaultData.com.miyawaki.glean-mac"
        )
        XCTAssertEqual(
            GleanWebDataStore.migrationFlagKey(
                forBundleIdentifier: "com.miyawaki.glean-mac.headless"
            ),
            "GleanSharedWebDataStoreMigratedDefaultData.com.miyawaki.glean-mac.headless"
        )
    }
}

