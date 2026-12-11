#!/usr/bin/env bash
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)/skills"
DEST="${1:-}"

if [ -z "$DEST" ]; then
  if [ -d "$HOME/workspace/custom-skills" ]; then
    DEST="$HOME/workspace/custom-skills"
  else
    DEST="$HOME/.muse/skills"
  fi
fi

case "$DEST" in
  ""|"/"|"$HOME"|"$HOME/")
    echo "refusing unsafe install destination: $DEST" >&2
    exit 2
    ;;
esac

mkdir -p "$DEST"
for skill in "$SRC"/*/; do
  name="$(basename "$skill")"
  rm -rf "$DEST/$name"
  cp -r "$skill" "$DEST/$name"
  echo "installed $name"
done
echo "muse-adaptive-learning skills installed to $DEST"
