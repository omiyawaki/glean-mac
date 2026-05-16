import SwiftUI

/// `--background` is consumed by ContentView.applyBackgroundLaunchModeIfNeeded
/// to demote this launch into a no-Dock, no-menubar, offscreen-window
/// daemon — used by the launchd unit on the home backend. Interactive
/// launches (no flag) keep the standard Glean.app behaviour.
enum LaunchMode {
    static var isBackground: Bool {
        CommandLine.arguments.contains("--background")
    }
}

@main
struct GleanMacApp: App {
    init() {
        #if DEBUG
        IntrospectionServer.shared.start()
        #endif
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
        .windowStyle(.titleBar)
        .windowToolbarStyle(.unified)
    }
}
