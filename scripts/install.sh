#!/usr/bin/env sh
# Install the ASDLC workflow layer for THIS project only. Nothing is installed globally.
#
#   scripts/install.sh
#
# Everything lands inside the repository:
#   asdlc/.venv       florque-memory (memory-engine, from the submodule) and the asdlc CLI
#   .asdlc/data       graph databases and the generated asdlc memory skill (MEMORY_DATA_DIR)
#   .claude/skills    links to the memory skill and the ASDLC role skills, read by Claude Code
#   scripts/asdlc     wrapper that runs this project's CLI with this project's data and skills
#
# Steps:
#   1. make sure the florque-memory submodule is checked out
#   2. create the project venv (uv sync), which installs memory-engine and asdlc from this checkout
#   3. build the asdlc ontology's memory skill into .asdlc/data and link it into .claude/skills
#   4. link each ASDLC role skill under skills/ into .claude/skills
#   5. run `scripts/asdlc doctor` to verify
set -e
root="$(cd "$(dirname "$0")/.." && pwd -P)"
memory="$root/florque-memory"
venv="$root/asdlc/.venv"
data="$root/.asdlc/data"
skills_dir="$root/.claude/skills"

say() { printf '==> %s\n' "$1"; }
die() { echo "error: $1" >&2; exit 1; }

[ "$#" -eq 0 ] || die "install.sh takes no arguments: installs are per project"

# 0. prerequisites
command -v uv >/dev/null 2>&1 || die "uv is required (per-project venv): https://docs.astral.sh/uv/"

# 1. submodule
if [ ! -f "$memory/pyproject.toml" ]; then
  say "fetching the florque-memory submodule"
  git -C "$root" submodule update --init florque-memory
fi

# 2. project venv: memory-engine (submodule) + asdlc, both editable from this checkout
say "creating the project environment in asdlc/.venv"
uv sync --quiet --project "$root/asdlc"
[ -x "$venv/bin/memory-engine" ] || die "memory-engine was not installed into $venv"

mkdir -p "$data" "$skills_dir"
export MEMORY_DATA_DIR="$data"

# The project graph is shared state: this script must never change it. Record its checksum now and
# verify it at the end; any change is an error, not a silent re-stamp.
graph="$data/asdlc.lbdb"
graph_sum=""
[ -f "$graph" ] && graph_sum="$(shasum -a 256 "$graph" | cut -d' ' -f1)"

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

# 3. the ASDLC ontology's memory skill, generated into the project data dir
ontology="$root/asdlc/src/asdlc/ontology/asdlc_linkml.yaml"
[ -f "$ontology" ] || die "ontology file missing: $ontology"
say "building the asdlc memory skill into .asdlc/data"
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

# 4. the ASDLC role skills
say "linking ASDLC skills into .claude/skills"
for skill_dir in "$root"/skills/*/; do
  link_skill "${skill_dir%/}" "$(basename "$skill_dir")"
done

# 5. verify
say "checking the installation"
"$root/scripts/asdlc" doctor || die "asdlc doctor reports problems (see above)"
if [ -n "$graph_sum" ]; then
  [ "$(shasum -a 256 "$graph" | cut -d' ' -f1)" = "$graph_sum" ] || die "the project graph changed during install: $graph"
  say "project graph unchanged: $graph"
fi
say "ASDLC is installed for this project. Start a new agent session in $root to pick up the skills."
