#!/usr/bin/env bash
# Builds TrashCat with AltTester Unity SDK 1.8.2 instead of the submodule's 2.3.0 (Windows, Git Bash).
#
# Why: SDK 2.x needs AltTester Desktop/Server, which needs a licence key. SDK 1.8.2 runs in Server mode inside
# the game (it listens on ALTTESTER_PORT itself), so tests can run without a licence. See docs/KnownLimitations.md.
#
# What it changes in the local TrashCat clone (game code is not touched; everything replaced is moved to
# $BACKUP and can be restored with --restore):
#   Assets/AltTester-Unity-SDK (2.3.0 submodule)  -> replaced by Assets/AltTester from SDK 1.8.2 (no Examples)
#   Assets/Editor/BuildTrashCat.cs (2.x API)       -> replaced by scripts/unity/BuildTrashCatSdk1.cs
#
#   SDK_REPO: a clone of github.com/alttester/AltTester-Unity-SDK (official; 1.8.2 is in its history)
set -euo pipefail

UNITY_PATH="${UNITY_PATH:-/c/Program Files/Unity/Hub/Editor/2021.3.45f2/Editor/Unity.exe}"
PROJECT="$(cd "${TRASHCAT_PROJECT:-../trashcat-refs/trashcat/TrashCat}" && pwd)"
SDK_REPO="$(cd "${SDK_REPO:-../trashcat-refs/sdk-history}" && pwd)"
SDK_COMMIT="${SDK_COMMIT:-e27fe1e7}"   # "Update Changelog for 1.8.2 Hotfix", 2023-02-01
BACKUP="${BACKUP:-$(dirname "$PROJECT")/../sdk2-backup}"
HERE="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$(pwd)/artifacts/build-logs"
export ALTTESTER_PORT="${ALTTESTER_PORT:-13000}"
mkdir -p "$LOG_DIR" "$BACKUP"

if [ "${1:-}" = "--restore" ]; then
  rm -rf "$PROJECT/Assets/AltTester" "$PROJECT/Assets/AltTester.meta" "$PROJECT/Assets/Editor/BuildTrashCatSdk1.cs"*
  mv "$BACKUP/AltTester-Unity-SDK" "$BACKUP/AltTester-Unity-SDK.meta" "$PROJECT/Assets/"
  mv "$BACKUP/BuildTrashCat.cs" "$BACKUP/BuildTrashCat.cs.meta" "$PROJECT/Assets/Editor/"
  echo "Restored SDK 2.3.0 setup"; exit 0
fi

if [ -d "$PROJECT/Assets/AltTester-Unity-SDK" ]; then
  mv "$PROJECT/Assets/AltTester-Unity-SDK" "$PROJECT/Assets/AltTester-Unity-SDK.meta" "$BACKUP/"
  mv "$PROJECT/Assets/Editor/BuildTrashCat.cs" "$PROJECT/Assets/Editor/BuildTrashCat.cs.meta" "$BACKUP/"
fi

if [ ! -d "$PROJECT/Assets/AltTester" ]; then
  tmp="$(mktemp -d)"
  git -C "$SDK_REPO" archive "$SDK_COMMIT" Assets/AltTester Assets/AltTester.meta | tar -x -C "$tmp"
  rm -rf "$tmp/Assets/AltTester/Examples" "$tmp/Assets/AltTester/Examples.meta"
  mv "$tmp/Assets/AltTester" "$tmp/Assets/AltTester.meta" "$PROJECT/Assets/"
  rm -rf "$tmp"
fi
cp "$HERE/unity/BuildTrashCatSdk1.cs" "$PROJECT/Assets/Editor/BuildTrashCatSdk1.cs"

echo ">> BuildTrashCatSdk1.WindowsBuildFromCommandLine (log: $LOG_DIR/buildWindowsSdk1.log)"
if ! "$UNITY_PATH" -batchmode -stackTraceLogType None -projectPath "$PROJECT" \
      -executeMethod BuildTrashCatSdk1.WindowsBuildFromCommandLine -logFile "$LOG_DIR/buildWindowsSdk1.log" -quit; then
  grep -E "error CS[0-9]+" "$LOG_DIR/buildWindowsSdk1.log" | sort -u || true
  tail -n 40 "$LOG_DIR/buildWindowsSdk1.log"
  exit 1
fi
echo "Built: $PROJECT/TrashCatBuild/TrashCat.exe (AltTester SDK 1.8.2, server mode, port $ALTTESTER_PORT)"
