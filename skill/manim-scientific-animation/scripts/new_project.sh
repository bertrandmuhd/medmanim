#!/usr/bin/env bash
# Scaffold a new Manim production using this skill's lib, scripts and production-log templates.
# usage: scripts/new_project.sh /path/to/project [topic_slug] [--silent]
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"; P="$1"; SLUG="${2:-topic}"; SILENT="${3:-}"
mkdir -p "$P"/{config,research/references,storyboard,scenes/lib,scenes/$SLUG,previews,inspection/{frames,contact_sheets},final,reports,tools,tests,proto}
[ "$SILENT" = "--silent" ] || mkdir -p "$P"/{script,audio/{narration,sfx}}
cp "$SKILL"/lib/*.py "$P/scenes/lib/"
cp "$SKILL"/scripts/*.py "$SKILL"/scripts/*.sh "$P/tools/"; rm -f "$P/tools/new_project.sh"
cp "$SKILL/templates/storyboard.template.md" "$P/storyboard/storyboard.md"
cp "$SKILL/templates/skill_usage.template.md" "$P/skill_usage.md"
cp "$SKILL/templates/scope_card.template.md" "$P/scope_card.md"
cp "$SKILL/templates/gate_checklist.template.md" "$P/gates.md"
[ "$SILENT" = "--silent" ] || cp "$SKILL/templates/narration.template.json" "$P/script/narration.json"
cat > "$P/.gitignore" <<'GI'
.venv/
__pycache__/
.env
*.key
secrets*
media/
tmp/
audio/narration/cache/
audio/mix/
inspection/frames/
*.wav
*.mp4
*.mov
GI
[ -d "$P/.git" ] || git -C "$P" init -q
echo "project scaffolded at $P — next: fill skill_usage.md while reading the skill, then scope_card.md"
