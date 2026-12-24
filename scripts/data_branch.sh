#!/usr/bin/env bash
# Keeps the last good copy of every feed on a "data" branch that always has
# exactly one commit, so hourly updates never grow the repository's history.
set -euo pipefail
cd "$(dirname "$0")/.."

case "${1:-}" in
restore)
	mkdir -p site/data
	if git ls-remote --exit-code --heads origin data >/dev/null; then
		git fetch --quiet --depth 1 origin data
		git archive FETCH_HEAD | tar -x -C site/data
		echo "Restored $(ls site/data | wc -l | tr -d ' ') files"
	else
		echo "No data branch yet"
	fi
	;;
save)
	export GIT_INDEX_FILE
	GIT_INDEX_FILE="$(mktemp -d)/index"
	git --work-tree=site/data add --all --force .
	commit=$(git commit-tree "$(git write-tree)" -m "Feed data $(date -u +%FT%TZ)")
	git push --quiet --force origin "$commit:refs/heads/data"
	echo "Saved feed data"
	;;
*)
	echo "usage: $0 restore|save" >&2
	exit 2
	;;
esac
