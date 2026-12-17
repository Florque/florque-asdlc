#!/usr/bin/env sh
# Install the ASDLC toolkit into a project.
#
#   scripts/install.sh [PROJECT_DIR]
#
# PROJECT_DIR is the project to install into (default: this toolkit repository itself). It must exist.
# Everything lands inside PROJECT_DIR; nothing is installed globally:
#   .asdlc/venv        florque-memory (memory-engine) and the asdlc CLI, built from this toolkit's lock file
#   .asdlc/toolkit     path of this toolkit, read by scripts/asdlc
#   .asdlc/data        the project graph (asdlc.lbdb is the only file meant to be tracked) and the memory skill
#   .claude/skills    links to the memory skill and the ASDLC role skills, read by Claude Code
#   scripts/asdlc      wrapper that runs the project's CLI with the project's data and skills
#
# The project graph is shared state: this script never changes it. Its checksum is verified at the end.
#
# Steps:
#   1. make sure the florque-memory submodule of this toolkit is checked out
#   2. create the project environment (uv sync --frozen, with the venv placed in the project)
#   3. write the wrapper and the toolkit pointer into the project
#   4. build the asdlc ontology's memory skill and link it, then link each ASDLC role skill
#   5. run `scripts/asdlc doctor` to verify
set -e
toolkit="$(cd "$(dirname "$0")/.." && pwd -P)"
memory="$toolkit/florque-memory"

say() { printf '==> %s\n' "$1"; }
die() { echo "error: $1" >&2; exit 1; }

[ "$#" -le 1 ] || die "usage: scripts/install.sh [PROJECT_DIR]"
target="${1:-$toolkit}"
[ -d "$target" ] || die "project directory does not exist: $target"
root="$(cd "$target" && pwd -P)"

venv="$root/.asdlc/venv"
data="$root/.asdlc/data"
skills_dir="$root/.claude/skills"

# 0. prerequisites
command -v uv >/dev/null 2>&1 || die "uv is required (per-project environment): https://docs.astral.sh/uv/"

# 1. submodule of the toolkit
if [ ! -f "$memory/pyproject.toml" ]; then
  say "fetching the florque-memory submodule"
  git -C "$toolkit" submodule update --init florque-memory
fi

say "installing the ASDLC toolkit into $root"
mkdir -p "$data" "$skills_dir"

# the project graph must survive: record its checksum now, verify it at the end
graph="$data/asdlc.lbdb"
graph_sum=""
[ -f "$graph" ] && graph_sum="$(shasum -a 256 "$graph" | cut -d' ' -f1)"

# 2. project environment: the toolkit's lock file, installed into the project's own .asdlc/venv
say "creating the project environment in $venv"
UV_PROJECT_ENVIRONMENT="$venv" uv sync --quiet --frozen --project "$toolkit/asdlc"
[ -x "$venv/bin/memory-engine" ] || die "memory-engine was not installed into $venv"

# 3. wrapper and toolkit pointer
printf '%s\n' "$toolkit" > "$root/.asdlc/toolkit"
if [ "$root" != "$toolkit" ]; then
  mkdir -p "$root/scripts"
  cp "$toolkit/scripts/asdlc" "$root/scripts/asdlc"
  chmod +x "$root/scripts/asdlc"
fi

export MEMORY_DATA_DIR="$data"
link_skill() {
  # $1 = skill directory to link, $2 = skill name
  link="$skills_dir/$2"
  if [ -e "$link" ] && [ ! -L "$link" ]; then
    echo "skip: $link exists and is not a symlink" >&2
    return
  fi
  ln -sfn "$1" "$link"
  echo "linked $link"
}

# 4a. the asdlc ontology's memory skill, generated into the project data dir
ontology="$toolkit/asdlc/src/asdlc/ontology/asdlc_linkml.yaml"
[ -f "$ontology" ] || die "ontology file missing: $ontology"
say "building the asdlc memory skill into $data"
result="$("$venv/bin/memory-engine" skill build "$ontology")" || { echo "$result" >&2; die "skill build failed"; }
read -r memory_skill memory_path <<SKILL
$(printf '%s' "$result" | "$venv/bin/python" -c 'import json,sys; d=json.load(sys.stdin); print(d["skill"], d["path"])')
SKILL
# a memory skill from an earlier ontology in this project is no longer linked
for old in "$skills_dir"/*-memory; do
  [ -L "$old" ] || continue
  case "$(readlink "$old")" in
    "$data"/*) [ "$(basename "$old")" = "$memory_skill" ] || { rm "$old"; echo "removed stale $old"; } ;;
  esac
done
link_skill "$memory_path" "$memory_skill"

# 4b. the ASDLC role skills from the toolkit
say "linking ASDLC skills into $skills_dir"
for skill_dir in "$toolkit"/skills/*/; do
  link_skill "${skill_dir%/}" "$(basename "$skill_dir")"
done

# 5. verify
say "checking the installation"
"$root/scripts/asdlc" doctor || die "asdlc doctor reports problems (see above)"
if [ -n "$graph_sum" ]; then
  [ "$(shasum -a 256 "$graph" | cut -d' ' -f1)" = "$graph_sum" ] || die "the project graph changed during install: $graph"
  say "project graph unchanged: $graph"
fi
say "ASDLC is installed in $root. Start a new agent session there to pick up the skills."
