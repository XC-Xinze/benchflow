# CLI Reference

BenchFlow uses a resource-verb pattern: `bench <resource> <verb>`.

---

## bench agent

### bench agent list

List all registered agents with their protocol and auth requirements.

```bash
bench agent list
```

### bench agent show

Show details for a specific agent.

```bash
bench agent show gemini
```

---

## bench eval

### bench eval create

Create and run an evaluation. This is the primary command for running benchmarks.

```bash
# From YAML config
bench eval create -f benchmarks/tb2-gemini-baseline.yaml

# Inline
bench eval create \
  -t .ref/terminal-bench-2 \
  -a gemini \
  -m gemini-3.1-flash-lite-preview \
  -e daytona \
  -c 64
```

| Flag | Default | Description |
|------|---------|-------------|
| `--config`, `-f` | — | YAML config file |
| `--tasks-dir`, `-t` | — | Task dir (single task with task.toml, or parent of many tasks) |
| `--agent`, `-a` | `claude-agent-acp` | Agent name from registry |
| `--model`, `-m` | agent default | Model ID; prefix with `anthropic-vertex/`, `google-vertex/` etc. to route via Vertex |
| `--env`, `-e` | `docker` | Environment: docker or daytona |
| `--concurrency`, `-c` | `4` | Max concurrent tasks (batch mode only) |
| `--jobs-dir`, `-o` | `jobs` | Output directory |
| `--sandbox-user` | `agent` | Sandbox user (`none` for root) |
| `--skills-dir`, `-s` | — | Skills directory mounted into the sandbox |
| `--agent-env`, `--ae` | — | Extra agent env var `KEY=VALUE` (repeatable) |

#### Vertex AI example

`google-vertex/` and `anthropic-vertex/` model prefixes auto-inject GCP ADC
credentials from `~/.config/gcloud/application_default_credentials.json` and
forward `GOOGLE_CLOUD_PROJECT` / `GOOGLE_CLOUD_LOCATION` from the host shell.
No flags required if those are already set:

```bash
bench eval create -t tasks/my-task -a openclaw \
  -m anthropic-vertex/claude-opus-4-6
```

Use `--ae` for any agent env vars not in the auto-inherit whitelist (e.g.
`CLAUDE_CODE_USE_VERTEX=1` for the Claude Code CLI agent path).

### bench eval list

List recent evaluations as a table with reward, agent, and model. Single-task
runs read the trial's `result.json`; batch runs read `summary.json`.

```bash
bench eval list                  # newest 20 from ./jobs
bench eval list jobs/ -n 5       # newest 5 from ./jobs
```

| Flag | Default | Description |
|------|---------|-------------|
| `jobs_dir` (positional) | `jobs` | Directory to scan |
| `--limit`, `-n` | `20` | Max rows to show (newest first) |

### bench eval show

Pretty-print one trial: header (task / agent / model / reward / timing), the
list of tool calls, and the verifier's pass/fail counts plus each failed test
name and first-line message.

```bash
bench eval show latest                       # newest trial under ./jobs
bench eval show my-task__abc12345            # by trial name (or prefix)
bench eval show jobs/2026-04-25__.../my-task__abc12345   # by full path
bench eval show latest --full                # also dump tool call content
```

| Flag | Default | Description |
|------|---------|-------------|
| `trial` (positional) | — | Trial dir, trial name, or `latest` |
| `--jobs-dir`, `-o` | `jobs` | Where to look up bare trial names |
| `--full` | `false` | Include tool call content (long output) |

---

## bench skills

### bench skills eval

Evaluate a skill against its evals.json test cases.

```bash
bench skills eval skills/my-skill/ \
  -a gemini \
  -m gemini-3.1-flash-lite-preview \
  --env daytona
```

---

## bench tasks

### bench tasks init

Scaffold a new benchmark task.

```bash
bench tasks init my-new-task
bench tasks init my-new-task --dir tasks/
```

### bench tasks check

Validate a task directory (Dockerfile, instruction.md, tests/).

```bash
bench tasks check tasks/my-task
bench tasks check tasks/my-task --rubric rubrics/quality.md
```

---

## bench train

### bench train create

Run a reward-based training sweep.

```bash
bench train create \
  -t tasks/ \
  -a gemini \
  --sweeps 5 \
  --export ./training-data
```

---

## bench environment

### bench environment create

Create an environment from a task directory (spins up sandbox).

```bash
bench environment create tasks/my-task --backend daytona
```

### bench environment list

List active Daytona sandboxes.

```bash
bench environment list
```

---

## YAML Config Format

### Scene-based (recommended)

```yaml
task_dir: .ref/terminal-bench-2
environment: daytona
concurrency: 64

scenes:
  - name: solve
    roles:
      - name: agent
        agent: gemini
        model: gemini-3.1-flash-lite-preview
    turns:
      - role: agent
```

### Legacy flat (auto-converted)

```yaml
task_dir: .ref/terminal-bench-2
agent: gemini
model: gemini-3.1-flash-lite-preview
environment: daytona
concurrency: 64
max_retries: 2
```

### Multi-scene (BYOS skill generation)

```yaml
task_dir: tasks/
environment: daytona
concurrency: 10

scenes:
  - name: skill-gen
    roles:
      - name: creator
        agent: gemini
        model: gemini-3.1-flash-lite-preview
    turns:
      - role: creator
        prompt: "Analyze the task and write a skill document to /app/generated-skill.md"

  - name: solve
    roles:
      - name: solver
        agent: gemini
        model: gemini-3.1-flash-lite-preview
    turns:
      - role: solver
```

---

## Deprecated Commands

These still work but are hidden from `--help`:

| Old command | Replacement |
|-------------|-------------|
| `benchflow run` | `bench eval create -t <task>` |
| `benchflow job` | `bench eval create -f <yaml>` |
| `benchflow agents` | `bench agent list` |
| `benchflow eval` | `bench skills eval` |
| `benchflow metrics` | `bench eval list --detail` |
| `benchflow view` | (planned: `bench trajectory show`) |
| `benchflow cleanup` | `bench environment list` + delete |
| `benchflow skills install` | Skills are folders, not packages |
