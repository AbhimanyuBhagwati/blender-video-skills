#!/bin/sh
# Installs the skills for Claude Code by linking each one into ~/.claude/skills, so a `git pull` here updates them.
#   ./install.sh            link them
#   ./install.sh --copy     copy them instead (for a computer without this folder)
# Skills that are already there and are not links made by this script are left alone.
set -e
here=$(cd "$(dirname "$0")" && pwd)
dest="${CLAUDE_SKILLS:-$HOME/.claude/skills}"
mkdir -p "$dest"
for skill in "$here"/skills/*/; do
  skill=${skill%/}
  name=$(basename "$skill")
  target="$dest/$name"
  if [ -e "$target" ] && [ ! -L "$target" ]; then
    echo "  $name: $target already exists and is not a link; left alone"
    continue
  fi
  if [ "$1" = "--copy" ]; then
    if [ -L "$target" ]; then
      echo "  $name: $target is a link; remove it first to copy instead"
      continue
    fi
    cp -R "$skill" "$target"
    echo "  $name: copied to $target"
  else
    ln -sfn "$skill" "$target"
    echo "  $name: linked $target -> $skill"
  fi
done
echo "Done. Start a new Claude Code session, then ask for a video; /skills lists them."
