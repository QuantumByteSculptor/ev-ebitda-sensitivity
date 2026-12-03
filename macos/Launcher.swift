import AppKit
import UniformTypeIdentifiers
import WebKit

@main
final class Launcher: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKScriptMessageHandlerWithReply {
    private var window: NSWindow?
    private var python: URL?
    private var script: URL?

    static func main() {
        let application = NSApplication.shared
        let launcher = Launcher()
        application.delegate = launcher
        application.setActivationPolicy(.regular)
        let menu = NSMenu()
        let appMenuItem = NSMenuItem()
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Quit EV/EBITDA Dashboard",
                        action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appMenuItem.submenu = appMenu
        menu.addItem(appMenuItem)
        application.mainMenu = menu
        withExtendedLifetime(launcher) {
            application.run()
        }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let project = Bundle.main.bundleURL.deletingLastPathComponent()
        let script = project.appendingPathComponent("dashboard.py")
        let assets = project.appendingPathComponent("dashboard", isDirectory: true)
        let index = assets.appendingPathComponent("index.html")
        guard [script, index].allSatisfy({ FileManager.default.isReadableFile(atPath: $0.path) }) else {
            showError("Keep the launcher inside the ev-ebitda-sensitivity project folder.")
            return
        }
        let configuredPython = Bundle.main.object(forInfoDictionaryKey: "DashboardPython") as? String
        let interpreter = PythonInterpreter(project: project, configuredPath: configuredPython)
        guard let python = interpreter.find() else {
            showError("A working Python 3.8 or later is required. Set EV_EBITDA_PYTHON to its absolute path or rebuild the app with that path. See the project README.")
            return
        }
        self.python = python
        self.script = script

        let configuration = WKWebViewConfiguration()
        configuration.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "dashboard")
        let webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self

        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1160, height: 900),
                              styleMask: [.titled, .closable, .miniaturizable, .resizable],
                              backing: .buffered, defer: false)
        window.title = "EV/EBITDA Dashboard"
        window.appearance = NSAppearance(named: .darkAqua)
        webView.underPageBackgroundColor = NSColor(calibratedWhite: 9.0 / 255, alpha: 1)
        window.contentView = webView
        window.minSize = NSSize(width: 420, height: 420)
        window.center()
        self.window = window
        webView.loadFileURL(index, allowingReadAccessTo: assets)
        window.makeKeyAndOrderFront(nil)
        NSApplication.shared.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        let url = action.request.url
        if let url, url.scheme == "https", action.navigationType == .linkActivated {
            NSWorkspace.shared.open(url)
        }
        decisionHandler(url?.isFileURL == true ? .allow : .cancel)
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void) {
        guard message.frameInfo.isMainFrame, let python, let script,
              let request = message.body as? [String: Any],
              let path = request["path"] as? String,
              let data = try? JSONSerialization.data(withJSONObject: request), data.count <= 8192 else {
            replyHandler(nil, "Invalid dashboard request.")
            return
        }
        DispatchQueue.global(qos: .userInitiated).async {
            let process = Process()
            let input = Pipe()
            let output = Pipe()
            process.executableURL = python
            process.arguments = [script.path, "--native-request"]
            process.currentDirectoryURL = script.deletingLastPathComponent()
            process.standardInput = input
            process.standardOutput = output
            process.standardError = FileHandle.nullDevice
            let response = try? Self.run(process, input: input, output: output, data: data)
            DispatchQueue.main.async {
                if let error = response?["error"] as? String {
                    replyHandler(nil, error)
                } else if path == "/api/csv", let csv = response?["result"] as? String {
                    self.save(csv, replyHandler: replyHandler)
                } else if let result = response?["result"] {
                    replyHandler(result, nil)
                } else {
                    replyHandler(nil, "The dashboard could not run its Python calculation.")
                }
            }
        }
    }

    private static func run(_ process: Process, input: Pipe, output: Pipe, data: Data) throws -> [String: Any]? {
        try process.run()
        defer { if process.isRunning { process.terminate() } }
        try input.fileHandleForWriting.write(contentsOf: data)
        try input.fileHandleForWriting.close()
        let response = output.fileHandleForReading.readDataToEndOfFile()
        process.waitUntilExit()
        guard process.terminationStatus == 0 else { return nil }
        return try JSONSerialization.jsonObject(with: response) as? [String: Any]
    }

    private func save(_ csv: String, replyHandler: @escaping (Any?, String?) -> Void) {
        guard let window else {
            replyHandler(nil, "The dashboard window is unavailable.")
            return
        }
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.commaSeparatedText]
        panel.nameFieldStringValue = "sensitivity.csv"
        panel.beginSheetModal(for: window) { response in
            do {
                if response == .OK, let url = panel.url {
                    try csv.write(to: url, atomically: true, encoding: .utf8)
                }
                replyHandler(true, nil)
            } catch {
                replyHandler(nil, error.localizedDescription)
            }
        }
    }

    private func showError(_ message: String) {
        NSApplication.shared.activate(ignoringOtherApps: true)
        let alert = NSAlert()
        alert.messageText = "Could not open EV/EBITDA Dashboard"
        alert.informativeText = message
        alert.runModal()
        NSApplication.shared.terminate(nil)
    }
}
