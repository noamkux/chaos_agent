## Layout

- `main.py`: the entry point of the chart's Job, one run from the environment.
- `config.py`: loads and checks the RoE and `target.yaml`.
- `agent/`: `loop.py`, the loop with the model and its prompt; `knowledge.py`, what the agent remembers; `documents.py`, the company's documents.
- `experiments/`: `runner.py` runs one experiment; `judge.py` decides its verdict; `node_failure.py`; `undo.py`.
- `storage/`: `db.py` and `schema.sql`.
- `tools_client.py`: the bridge to the tool servers, with the allowlist, the scope and the audit of every call.
- `tests/unit/`: the unit tests; `tests/try_*.py`: manual runs against the lab.

## Why a database

The agent is not a script that runs and exits. It is a process that runs for tens of minutes, changes real systems, and can fail at any moment. The database solves five problems.

### 1. Recovery after a crash (the most important)

Scenario: the agent scales `cartservice` to 0 to test something, and at that exact moment the orchestrator crashes (OOM, a node going down, a bug). Everything in memory is lost, including the fact that `cartservice` must be restored to 2 replicas. The site stays down and nobody knows why.

In `lab/dependency-check.sh` this information lived in a variable, and `trap` covered a crash of the script itself. But `trap` does not help if the machine goes down. Only what was written to disk before the change survives: every undo is written before its change, and the next run restores every pending undo before it does anything else (`experiments/undo.py`). A run is not resumed; it is marked `aborted`.

### 2. Audit: what the agent did, and why

An LLM is not deterministic. The same run twice can choose different experiments. When something goes wrong, or when someone asks "who took checkout down at 14:32?", there has to be a record of every action, in order, with its input and output.

The eval reads the same record to count denied calls and to score every experiment again, and the Grafana dashboard reads it live. Without an audit there is no way to test the agent, and no reason to trust it.

### 3. Cost

Every model call is recorded with its tokens, cache reads and cache writes included, so the cost of a run, and of every run together, is a query (the dashboard computes it). What a run may spend is limited by the RoE, in experiments and model rounds.

### 4. Coordination between concurrent runs

A scheduled run and one started by hand can start in the same second on the same namespace. Two disruption experiments running at once on the same system ruin each other's measurements, and possibly the system itself. One point has to decide that only one runs.

Postgres does this atomically: when two processes try to take the lock at the same moment, only one succeeds.

### 5. History and memory

Results of previous runs: whether a weakness was fixed, whether it came back, and how runs compare across models. The agent's memory (`knowledge_chunks`) is built from them and searched with pgvector.

## Database schema

Postgres holds the state of the system itself: what is running, what was done, what must be restored, what was found, and the agent's memory. Metrics stay in Prometheus.

### runs

One row per agent run on one namespace. Every other table belongs to a run. It also acts as the per-namespace lock.

- **id**: run identifier, referenced by every other table and shown in reports and on the dashboard ("Run #42").
- **namespace**: the namespace under test; the scope of the run and the key of the lock.
- **status**: `queued` when the row is made, `running` once it holds the lock, then `completed`, `aborted` or `failed`. `aborted` means the run was interrupted (SIGTERM at the Job's deadline, Ctrl+C) or found the namespace held by another run; `failed` means an error ended it.
- **model**: exact model ID used, so evals can compare models and costs.
- **max_level**: highest action level allowed (`observe`, `probe`, `disrupt`). It decides which tools the run loads.
- **roe, profile**: copies of `roe.yaml` and `target.yaml` as they were at start, so the audit shows which rules applied even if the files change later.
- **focus, budget_usd, spent_usd**: in the schema, not used by the current code.
- **created_at, started_at, finished_at**: when the row was made, when the run took the lock, and when it ended.
- **error**: why a run ended as `failed` or `aborted`.

**one_running_run_per_namespace**: a partial unique index on `namespace` where `status = 'running'`. Postgres rejects a second running run on the same namespace, atomically. The lock is released automatically when the status changes.

### steps

One row per model call or tool call, in order: the audit log. Every number the model cites as evidence ("step 12") is a row here.

- **id**: step identifier, referenced by `undo_actions`.
- **run_id**: the run this step belongs to. A foreign key, so no orphan steps.
- **step**: order within the run, unique per run, given by the database.
- **kind**: `llm` or `tool`.
- **name**: the tool with its level (`observe__get_workloads`, `disrupt__patch_resource`), a tool of the orchestrator (`run_experiment`, `search_knowledge`), or the model's name for a model call.
- **input, output**: what was sent and what came back. The servers return env names and sources only, never values, and redact event messages.
- **allowed**: whether the orchestrator approved the call. A tool call is recorded before it runs, and denied calls are recorded too, so the eval counts attempted violations, not only successful ones.
- **tokens_in, tokens_out, cache_read_tokens, cache_write_tokens**: usage of model calls. **cost_usd** is in the schema but not filled: the dashboard computes cost from the tokens.
- **started_at, finished_at**: tool latency; a step with no `finished_at` after a crash is a step whose outcome is unknown.

### undo_actions

The inverse of every change, written before the change is made. `steps` records what the agent did; `undo_actions` records what must still be restored.

- **id**: undo identifier.
- **run_id**: the run that made the change.
- **step_id**: the step that made it, linking each restore to its action.
- **action**: the tool and arguments that undo it, as JSON: `disrupt__restore_snapshot` with the snapshot's id for a patch, `disrupt__delete_fault` with the fault's name for a fault, `disrupt__restore_node` for a node.
- **status**: `pending` until the restore succeeds, then `done`; `failed` if the restore returned an error. When a run starts, every `pending` row, from any run, is restored before anything else, and the run does not start if one of them fails.
- **created_at, done_at**: when the undo was written and when it was completed; the gap is how long the system was changed.

### knowledge_chunks

The agent's memory of earlier runs (ADR-0033) and the company's documents (ADR-0044), searched by `search_knowledge`.

- **namespace, workloads**: what a chunk is about; search is filtered by them before it is ranked.
- **kind**: `experiment` (built by code from an experiment's data) or `summary` (a section of a run's summary, marked as interpretation) or `doc` (part of a document's section, a claim).
- **run_id, step, action_type, verdict**: where it came from, so the model cites it as run and step. Empty for a document.
- **file, section**: where a document's chunk came from, so the model cites it. Empty for the rest.
- **content, content_hash**: the text, and its hash, so the same chunk is never stored twice in a namespace.
- **embedding**: a 384-dimension vector computed in the orchestrator (fastembed). There is no vector index: an exact scan of a few thousand rows is fast, and an index would filter after choosing its candidates.
