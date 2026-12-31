# Clones the company's documents for one run (ADR-0044). Always exits 0: a run first restores what an interrupted
# run left changed, so a Git server that is down must not stop it. The orchestrator then uses the documents of
# the last run that got them, and says so.
# From the environment: DOCS_REPOSITORY, DOCS_REF (a branch or a tag; empty is the default branch), DOCS_PATH
# (a folder in the repository; empty is all of it).
docs="${DOCS_ROOT:-/docs}"
credentials="${DOCS_CREDENTIALS:-/etc/docs-git}"
export HOME="$docs" GIT_TERMINAL_PROMPT=0

if [ -f "$credentials/password" ]; then
  # Read from the mounted Secret when Git asks, and only for this server: never in a URL or on a command line.
  server="$(echo "$DOCS_REPOSITORY" | cut -d/ -f1-3)"
  git config --global "credential.$server.helper" \
    "!f() { [ \"\$1\" = get ] || return 0; echo \"username=\$(cat '$credentials/username' 2>/dev/null || echo git)\"; echo \"password=\$(cat '$credentials/password')\"; }; f"
fi
if [ -f "$credentials/ca.crt" ]; then export GIT_SSL_CAINFO="$credentials/ca.crt"; fi

# Only the last commit, and only the files under DOCS_PATH, so a large repository costs little.
# core.symlinks=false: a link in the repository becomes a small text file and points at nothing.
clone() {
  timeout 120 git clone --quiet --depth 1 --single-branch --no-tags --filter=blob:none --no-checkout \
    --config core.symlinks=false ${DOCS_REF:+--branch "$DOCS_REF"} -- "$DOCS_REPOSITORY" "$docs/repo" &&
  cd "$docs/repo" &&
  { [ -z "$DOCS_PATH" ] || git sparse-checkout set "$DOCS_PATH"; } &&
  timeout 120 git checkout --quiet &&
  git rev-parse HEAD > "$docs/commit"
}

if clone; then
  echo "documents at commit $(cat "$docs/commit")"
else
  echo "the documents could not be cloned; the run goes on with the ones it already has" >&2
  cd / && rm -rf "$docs/repo" "$docs/commit"
fi
exit 0
