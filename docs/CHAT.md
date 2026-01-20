# RAG-K8S Terminal Chat Interface

A terminal-based chat interface for conversational interaction with the Kubernetes agent.

## Features

- **Terminal UI (TUI)**: Rich interactive terminal interface using Textual framework
- **Persistent History**: Conversations saved across sessions in JSONL format
- **Natural Language**: Parse user intent from conversational text
- **Safety First**: Always confirms kubectl commands before execution
- **Conversational Q&A**: Ask questions about Kubernetes and get intelligent responses
- **Session Management**: Resume conversations across terminal sessions
- **Markdown Rendering**: Rich formatting for code blocks and command previews

## Installation

Install the dependencies:

```bash
pip install -e .
```

This will install all required dependencies including:
- `textual>=0.50.0` - Terminal UI framework
- `mlx-lm>=0.8.0` - MLX local LLM
- All other existing dependencies

## Quick Start

### Start a New Chat Session

```bash
python -m agent.cli
```

### Start with a Specific Namespace

```bash
python -m agent.cli --namespace production
```

### Load an Existing Session

```bash
python -m agent.cli --session <session-id>
```

### List All Sessions

```bash
python -m agent.cli --list-sessions
```

### Use a Different Model

```bash
python -m agent.cli --model mlx-community/Llama-3.2-3B-Instruct-4bit
```

## Usage

### Natural Language Commands

The chat interface understands natural language commands for Kubernetes operations.

**Examples:**

- `restart api deployment in prod`
- `show logs from nginx-pod in kube-system`
- `describe deployment/frontend in staging`
- `scale web-server deployment to 3 replicas in production`
- `get status of postgres pod in default`
- `drain node worker-1`
- `flux-reconcile kustomization/app in flux-system`

**Supported Operations:**

- **restart** - Rolling restart of deployments
- **logs** - View pod logs
- **describe** - Get detailed resource information
- **status/get** - View resource status
- **scale** - Scale deployments/statefulsets
- **diagnose/debug** - Troubleshoot resources
- **events** - Show cluster events
- **top** - Show resource metrics
- **cordon/uncordon/drain** - Node maintenance
- **flux-*** - FluxCD operations
- **gh-*** - GitHub Actions operations

### System Commands

- `/help` - Show available commands and examples
- `/clear` - Clear current session history
- `/sessions` - List all available sessions
- `/namespace <ns>` - Change default namespace
- `/quit` or `/exit` - Exit the chat

### General Q&A

Ask conversational questions about Kubernetes:

- "What is a Kubernetes deployment?"
- "How do I debug a pod?"
- "What's the difference between a deployment and a statefulset?"
- "Explain how to troubleshoot a crashlooping pod"

The assistant will provide helpful explanations and suggest relevant commands.

## Command Flow

When you execute a K8s command:

1. **Parse**: Natural language is converted to structured command
2. **Generate**: LLM generates the actual kubectl command using RAG context
3. **Validate**: Command is validated against safety rules
4. **Confirm**: Preview command and ask for confirmation
5. **Execute**: Run the command after user confirms
6. **Display**: Show results in the chat

### Example Interaction

```
User: restart api deployment in prod