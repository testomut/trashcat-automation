#!/usr/bin/env bash
# Builds an AltTester-instrumented Windows player of TrashCat, repeating the steps of
# alttester/trashcat/.github/workflows/main.yml (Windows branch). Run from Git Bash.
#
#   UNITY_PATH="/c/Program Files/Unity/Hub/Editor/2021.3.45f2/Editor/Unity.exe" \
#   TRASHCAT_PROJECT=../trashcat-refs/trashcat/TrashCat \
#   scripts/build_trashcat_windows.sh
#
# Output: $TRASHCAT_PROJECT/TrashCatBuild/TrashCat.exe, Unity logs in artifacts/build-logs/.
set -euo pipefail

UNITY_PATH="${UNITY_PATH:-/c/Program Files/Unity/Hub/Editor/2021.3.45f2/Editor/Unity.exe}"
PROJECT="$(cd "${TRASHCAT_PROJECT:-../trashcat-refs/trashcat/TrashCat}" && pwd)"
LOG_DIR="$(pwd)/artifacts/build-logs"
mkdir -p "$LOG_DIR"

# BuildTrashCat.cs bakes these into the build; without ALTSERVER_PORT it uses 13010,
# while AltTester Desktop defaults to 13000.
export ALTSERVER_HOST="${ALTSERVER_HOST:-127.0.0.1}"
export ALTSERVER_PORT="${ALTSERVER_PORT:-13000}"

[ -x "$UNITY_PATH" ] || { echo "Unity not found at: $UNITY_PATH" >&2; exit 2; }
[ -d "$PROJECT/Assets/AltTester-Unity-SDK/Assets" ] || {
  echo "AltTester SDK submodule missing; run: git submodule update --init" >&2; exit 2; }

# The SDK submodule carries its own TextMesh Pro folder that duplicates the project's (CI step
# "Cleanup duplicate TextMesh Pro").
rm -rf "$PROJECT/Assets/AltTester-Unity-SDK/Assets/TextMesh Pro"

run_unity() {
  local method="$1" log="$LOG_DIR/$2"
  echo ">> $method (log: $log)"
  if ! "$UNITY_PATH" -batchmode -stackTraceLogType None -projectPath "$PROJECT" \
        -executeMethod "$method" -logFile "$log" -quit; then
    grep -E "error CS[0-9]+" "$log" | sort -u || true
    tail -n 60 "$log"
    exit 1
  fi
}

# Addressables must be built before the player (README of alttester/trashcat).
run_unity AddressablesBuilder.BuildAddressablesForCurrentPlatform buildAddressables.log
run_unity BuildTrashCat.WindowsBuildFromCommandLine buildWindows.log

echo "Built: $PROJECT/TrashCatBuild/TrashCat.exe (AltTester server $ALTSERVER_HOST:$ALTSERVER_PORT)"
