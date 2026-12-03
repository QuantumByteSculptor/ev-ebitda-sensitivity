#!/bin/bash
set -euo pipefail

project_dir="$(cd "$(dirname "$0")/.." && pwd)"
app_name="EV-EBITDA Dashboard.app"
destination="$project_dir/$app_name"
build_dir="$(mktemp -d "${TMPDIR:-/tmp}/ev-ebitda.XXXXXX")"
app="$build_dir/$app_name"
backup="$build_dir/previous.app"

cleanup() {
    if [[ -d "$backup" && ! -e "$destination" ]]; then
        if ! mv "$backup" "$destination"; then
            printf 'Could not restore the previous app from %s\n' "$backup" >&2
            return
        fi
    fi
    rm -rf "$build_dir"
}
trap cleanup EXIT

mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp "$project_dir/macos/Info.plist" "$app/Contents/Info.plist"
cp "$project_dir/macos/Sensitivity.icns" "$app/Contents/Resources/Sensitivity.icns"
if [[ -n "${EV_EBITDA_PYTHON:-}" ]]; then
    if [[ "$EV_EBITDA_PYTHON" != /* || ! -x "$EV_EBITDA_PYTHON" ]] ||
        ! "$EV_EBITDA_PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 8))'; then
        printf 'EV_EBITDA_PYTHON must be the absolute path to a working Python 3.8 or later.\n' >&2
        exit 1
    fi
    plutil -insert DashboardPython -string "$EV_EBITDA_PYTHON" "$app/Contents/Info.plist"
fi

xcrun swiftc -parse-as-library -O -target "$(uname -m)-apple-macos13.0" \
    -framework AppKit -framework WebKit \
    "$project_dir/macos/Launcher.swift" "$project_dir/macos/PythonInterpreter.swift" \
    -o "$app/Contents/MacOS/EVEbitdaDashboard"
codesign --sign - "$app"
codesign --verify --strict "$app"

if [[ -e "$destination" ]]; then
    mv "$destination" "$backup"
fi
mv "$app" "$destination"
printf 'Built %s\n' "$destination"
