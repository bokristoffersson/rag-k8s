# RAG-K8S Terminal Chat Interface

A terminal-based chat interface for conversational interaction with the Kubernetes agent, similar to Claude.ai but running locally in your terminal.

## Features

- **Rich Terminal UI**: Interactive chat interface built with Textual framework
- **Persistent History**: Conversations automatically saved across sessions in JSONL format
- **Natural Language Commands**: Parse user intent from conversational text
- **Safety-First Execution**: Always previews and confirms kubectl commands before execution
- **Conversational Q&A**: Ask questions about Kubernetes concepts and best practices
- **Session Management**: Resume and switch between multiple conversation sessions
- **Markdown Rendering**: Beautiful code blocks, syntax highlighting, and formatted output
- **Keyboard Shortcuts**: Ctrl+C to quit, Ctrl+L to clear history

## Installation

The chat interface is included with the rag-k8s installation:

```bash
# Install dependencies
pip install -e .
```

New dependencies added for the chat interface:
- `textual>=0.50.0` - Terminal UI framework
- `mlx-lm>=0.8.0` - Already included for MLX inference
- `rich>=13.0.0` - Already included for terminal formatting

## Quick Start

### Start a New Chat

```bash
python -m agent.cli
```

This will:
1. Create a new session with a unique ID
2. Load the MLX model (first time only - takes ~5-10 seconds)
3. Open the interactive chat interface

### Common Options

```bash
# Start with a specific namespace as default
python -m agent.cli --namespace production

# Resume a previous session
python -m agent.cli --session bf85adce

# List all available sessions
python -m agent.cli --list-sessions

# Use a different model
python -m agent.cli --model mlx-community/Llama-3.2-1B-Instruct-4bit
```

## User Interface

### Layout

```
┌─ RAG-K8s Chat ─────────────────────────────────────────┐
│                                                          │
│  [Chat History - scrollable message list]               │
│                                                          │
│  ┌─ You ──────────────────────────────────────────┐    │
│  │ restart api deployment in prod                  │    │
│  └─────────────────────────────────────────────────┘    │
│                                                          │
│  ┌─ Assistant ────────────────────────────────────┐    │
│  │ **Command Preview:**                            │    │
│  │                                                  │    │
│  │ ```bash                                          │    │
│  │ kubectl rollout restart deployment/api -n prod   │    │
│  │ ```                                              │    │
│  │                                                  │    │
│  │ Type `yes` to execute, `no` to cancel.          │    │
│  └─────────────────────────────────────────────────┘    │
│                                                          │
├──────────────────────────────────────────────────────────┤
│ > [Input Box]                                            │
├──────────────────────────────────────────────────────────┤
│ Session: bf85adce... | Namespace: prod | Ctrl+C to quit │
└──────────────────────────────────────────────────────────┘
```

### Navigation

- **Type** - Enter messages in the input box
- **Enter** - Send message
- **Scroll** - Use arrow keys or mouse wheel to scroll chat history
- **Ctrl+L** - Clear current session history
- **Ctrl+C** - Quit the application

## Usage Patterns

### 1. Executing Kubernetes Commands

Use natural language to describe what you want to do:

**Examples:**
```
restart api deployment in prod
show logs from nginx-pod in kube-system
describe deployment/frontend in staging
scale web-server to 5 replicas in production
get status of all pods in default namespace
drain node worker-1
```

**Workflow:**
1. You type the natural language command
2. Assistant parses it and generates a kubectl command
3. Command is displayed with a preview
4. You type `yes` to execute or `no` to cancel
5. Results are shown in the chat

### 2. Asking Questions

Get help with Kubernetes concepts:

**Examples:**
```
What is a Kubernetes deployment?
How do I troubleshoot a crashlooping pod?
Explain the difference between a deployment and a statefulset
What are the best practices for resource limits?
How does the scheduler work?
```

The assistant provides conversational explanations using the same MLX model.

### 3. System Commands

Use slash commands for system operations:

| Command | Description |
|---------|-------------|
| `/help` | Show all available commands and examples |
| `/clear` | Clear current session history |
| `/sessions` | List all saved sessions |
| `/namespace <name>` | Change the default namespace |
| `/quit` or `/exit` | Exit the chat interface |

### 4. Session Management

**Create a new session:**
```bash
python -m agent.cli
```

**Resume a session:**
```bash
python -m agent.cli --list-sessions
# Copy the session ID you want
python -m agent.cli --session <session-id>
```

**View session in chat:**
```
/sessions
```

Sessions are stored in `~/.rag-k8s/sessions/` as JSONL files.

## Supported Operations

### Kubernetes Resources

- **deployment** - Deployments
- **pod** - Pods
- **statefulset** - StatefulSets
- **node** - Cluster nodes
- **service** - Services
- **namespace** - Namespaces
- **job** - Jobs
- **configmap** - ConfigMaps

### Operations (Intents)

- **restart** - Rolling restart of deployments/statefulsets
- **logs** - View container logs
- **describe** - Detailed resource information
- **status/get** - Current resource state
- **scale** - Change replica count
- **diagnose/debug** - Troubleshooting operations
- **events** - Cluster events
- **top** - Resource metrics (CPU/memory)
- **cordon/uncordon** - Mark node as (un)schedulable
- **drain** - Safely evict pods from node

### FluxCD Operations

- **flux-reconcile** - Force reconciliation
- **flux-suspend** - Suspend reconciliation
- **flux-resume** - Resume reconciliation
- **flux-status** - Check Flux status

### GitHub Actions Operations

- **gh-run-watch** - Watch workflow run
- **gh-run-list** - List workflow runs
- **gh-run-view** - View run details
- **gh-workflow-view** - View workflow details
- **gh-pr-list** - List pull requests
- **gh-pr-view** - View pull request

## Natural Language Parsing

The parser understands various ways to express commands:

**Restart Examples:**
- "restart api deployment in prod"
- "restart the api deployment"
- "rolling restart deployment/api in prod"

**Logs Examples:**
- "show logs from nginx-pod"
- "logs for nginx-pod in kube-system"
- "get logs from pod nginx-pod"

**Namespace Detection:**
- Explicit: "in prod", "in namespace production", "-n staging"
- Aliases: "prod" → "production", "dev" → "development"
- Default: Uses namespace specified with `--namespace` flag or "default"

## Configuration

### Chat Settings

Configuration in `agent/config.py`:

```python
CHAT_CONFIG = {
    "session_dir": Path.home() / ".rag-k8s" / "sessions",
    "max_context_messages": 10,  # Messages to include in LLM context
    "default_namespace": "default",
    "conversation_temperature": 0.7,  # Creativity for Q&A responses
    "conversation_max_tokens": 512,  # Max length for responses
}
```

### Model Selection

Default model: `mlx-community/Mistral-7B-Instruct-v0.3-4bit`

Change via CLI:
```bash
python -m agent.cli --model mlx-community/Llama-3.2-3B-Instruct-4bit
```

Or set `MODEL_ID` in `.env`:
```bash
MODEL_ID=mlx-community/Llama-3.2-1B-Instruct-4bit
```

## Safety and Validation

### Confirmation Flow

ALL kubectl commands require confirmation:

1. Natural language parsed to structured command
2. LLM generates actual kubectl command
3. Command validated against RBAC rules
4. **User must type "yes" to execute**
5. Command runs and results are displayed

### Validation Rules

Commands are validated before confirmation:
- Must include namespace flag (`-n <namespace>`)
- Must be in RBAC allowlist (see `org/rbac-allowlist.yaml`)
- Cannot violate namespace policies (see `org/namespaces.yaml`)

### Dangerous Operations

High-risk operations are blocked and safer alternatives suggested:
- `delete pod` → Suggests `rollout restart deployment`
- `kubectl delete` → Requires explicit override

## Session Storage

Sessions are stored as JSONL files in `~/.rag-k8s/sessions/`:

```jsonl
{"session_id": "bf85adce-...", "created_at": "2026-01-20T10:00:00", "last_updated": "2026-01-20T10:15:00"}
{"role": "user", "content": "restart api deployment in prod", "timestamp": "2026-01-20T10:00:05"}
{"role": "assistant", "content": "**Command Preview:**...", "timestamp": "2026-01-20T10:00:08"}
```

Each line is a JSON object, making it easy to:
- Parse with any JSON tool
- Append without rewriting the entire file
- Recover from crashes (append-only format)

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| **Ctrl+C** | Quit the chat application |
| **Ctrl+L** | Clear current session history |
| **Enter** | Send message |
| **Arrow Up/Down** | Scroll through chat history |
| **Page Up/Down** | Scroll faster |

## Troubleshooting

### Model Loading Issues

If the model fails to load:
```bash
# Try a smaller model
python -m agent.cli --model mlx-community/Llama-3.2-1B-Instruct-4bit

# Check model is downloaded
ls -lh ~/.cache/huggingface/hub/
```

### Parsing Issues

If commands aren't recognized:
1. Be explicit with resource types: "deployment", "pod", etc.
2. Include the namespace: "in prod", "in namespace staging"
3. Use full resource names: avoid pronouns like "it"

Good: "restart api deployment in prod"
Bad: "restart it"

### Session Issues

Clear corrupted sessions:
```bash
rm ~/.rag-k8s/sessions/<session-id>.jsonl
```

### Dependencies

If Textual isn't installed:
```bash
pip install textual>=0.50.0
```

## Architecture

### Component Overview

```
┌─────────────────────────────────────────────┐
│          Textual TUI (app.py)              │
│  ┌──────────────────────────────────────┐  │
│  │  ChatHistory Widget (scrollable)     │  │
│  │  ChatInput Widget (message entry)    │  │
│  │  StatusBar Widget (session info)     │  │
│  └──────────────────────────────────────┘  │
└────────────┬────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────┐
│      ChatOrchestrator (orchestrator.py)    │
│  - Intent classification (K8s vs Q&A)      │
│  - Confirmation flow management            │
│  - Response routing                        │
└────────────┬────────────────────────────────┘
             │
      ┌──────┴──────┐
      ▼             ▼
┌──────────┐  ┌────────────┐
│ NLParser │  │ChatPlanner│
│(parser.py)│  │(planner.py)│
│          │  │            │
│ K8s cmd  │  │  General   │
│ parsing  │  │    Q&A     │
└────┬─────┘  └──────┬─────┘
     │               │
     ▼               │
┌────────────┐       │
│ K8sExecTool│       │
│ (tool.py)  │       │
│            │       │
│ RAG+MLX    │       │
│ Validate   │<──────┘
│ Execute    │ (reuses model)
└────────────┘
     │
     ▼
┌────────────────────┐
│   kubectl command  │
└────────────────────┘
```

### File Structure

```
agent/
├── cli.py                  # Entry point
├── chat/
│   ├── __init__.py
│   ├── session.py          # Session management & JSONL persistence
│   ├── parser.py           # Natural language → k8s_exec payload
│   ├── planner.py          # Conversational LLM wrapper
│   └── orchestrator.py     # Routing & confirmation flow
├── tui/
│   ├── __init__.py
│   ├── app.py              # Main Textual application
│   └── widgets.py          # Custom widgets
└── tool.py                 # K8sExecTool (existing)
```

## Advanced Usage

### Using with Different Models

**Fastest (lower quality):**
```bash
python -m agent.cli --model mlx-community/Llama-3.2-1B-Instruct-4bit
```

**Balanced (recommended):**
```bash
python -m agent.cli --model mlx-community/Mistral-7B-Instruct-v0.3-4bit
```

**Highest Quality (slower):**
```bash
python -m agent.cli --model mlx-community/Meta-Llama-3-8B-Instruct-4bit
```

### Pre-loading Model

For faster startup, use server mode:
```bash
# Terminal 1: Start server with preloaded model
python -m agent.server --preload

# Terminal 2: Connect (model already loaded)
# Future feature: remote chat client
```

### Export Session

Sessions are already in JSONL format:
```bash
# View session
cat ~/.rag-k8s/sessions/<session-id>.jsonl

# Export to markdown
python -m agent.chat.export <session-id> > conversation.md
```

## Comparison with Other Interfaces

### Chat Interface vs. Python API

| Feature | Chat Interface | Python API |
|---------|---------------|------------|
| Natural language | ✅ Yes | ❌ Structured payloads |
| Confirmation | ✅ Interactive | ⚠️ Optional |
| History | ✅ Persistent | ❌ No |
| Q&A | ✅ Conversational | ❌ Commands only |
| Use case | Ad-hoc ops | Automation |

### Chat Interface vs. Server Mode

| Feature | Chat Interface | Server Mode |
|---------|---------------|-------------|
| Model loading | Per session | Once at startup |
| Latency | 5-10s first time | < 1s per request |
| Interactive | ✅ Terminal UI | ❌ HTTP API |
| Use case | Human operators | Claude Code integration |

## Examples

### Example 1: Restart Deployment

```
User: restart api deployment in prod