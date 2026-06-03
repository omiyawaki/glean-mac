import SwiftUI

/// `--background` is consumed by ContentView.applyBackgroundLaunchModeIfNeeded
/// to demote this launch into a no-Dock, no-menubar, offscreen-window
/// daemon. Used by the launchd unit on the work backend. Interactive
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
        // Skip the localhost HTTP server in --background mode. The headless
        // sibling bundle ("Glean Headless.app") runs on the same machine as
        // the foreground app and would otherwise contend for port 17317.
        // BacklogAutoDriver reaches the IntrospectionRegistry in-process —
        // it never needs the HTTP facade — so the headless instance loses
        // nothing by skipping the server.
        if !LaunchMode.isBackground {
            IntrospectionServer.shared.start()
        }
        #endif
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
        .windowStyle(.titleBar)
        .windowToolbarStyle(.unified)
        .commands {
            AddPaperCommands()
        }
    }
}
