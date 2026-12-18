#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ALL_SKILLS=(bazi guiguzi houhei kanyu liuyao meihua qimen sunzi-bingfa xinlixue zhouyi ziwei-doushu)

TARGET="all"
SKILLS=""
CUSTOM_DIR=""
DRY_RUN=0

usage() {
  cat <<EOF
Usage: ./install.sh [--target claude|dsh|antigravity|all] [--skills s1,s2] [--dir PATH] [--dry-run]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    --skills) SKILLS="$2"; shift 2 ;;
    --dir) CUSTOM_DIR="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown arg: $1" >&2; usage; exit 1 ;;
  esac
done

SELECTED=()
if [[ -z "$SKILLS" ]]; then
  SELECTED=("${ALL_SKILLS[@]}")
else
  IFS=',' read -ra SELECTED <<< "$SKILLS"
fi

TARGETS=()
if [[ -n "$CUSTOM_DIR" ]]; then
  TARGETS+=("$CUSTOM_DIR")
else
  case "$TARGET" in
    claude) TARGETS+=("$HOME/.claude/skills") ;;
    dsh) TARGETS+=("$HOME/.dsh/skills") ;;
    antigravity) TARGETS+=("$HOME/.gemini/config/skills") ;;
    all) TARGETS+=("$HOME/.claude/skills" "$HOME/.dsh/skills" "$HOME/.gemini/config/skills") ;;
    *) echo "Invalid target: $TARGET" >&2; exit 1 ;;
  esac
fi

for dest_root in "${TARGETS[@]}"; do
  echo "Target: $dest_root"
  [[ $DRY_RUN -eq 0 ]] && mkdir -p "$dest_root"
  for sk in "${SELECTED[@]}"; do
    src="$REPO_ROOT/$sk"
    dst="$dest_root/$sk"
    if [[ ! -d "$src" ]]; then
      echo "Unknown skill: $sk" >&2
      exit 1
    fi
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "  [DryRun] $src -> $dst"
    else
      rm -rf "$dst"
      cp -r "$src" "$dst"
      find "$dst" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
      echo "  [OK] $sk"
    fi
  done
done
