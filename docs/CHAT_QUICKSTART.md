# RAG-K8S Chat Interface - Quick Start

## 5-Minute Start Guide

### 1. Install

```bash
cd rag-k8s
pip install -e .
```

### 2. Launch Chat

```bash
python -m agent.cli
```

### 3. Try Commands

In the chat interface, try:

```
restart api deployment in prod
```

The assistant will:
1. Parse your natural language
2. Generate a kubectl command
3. Show you a preview
4. Wait for your confirmation

Type `yes` to execute!

### 4. Ask Questions

```
What is a Kubernetes deployment?
```

Get conversational answers about K8s concepts.

### 5. Use System Commands

```
/help              - Show all commands
/namespace staging - Change default namespace
/sessions          - List all sessions
/clear             - Clear history
/quit              - Exit
```

## Common Commands

### Operations

- **Restart**: `restart api deployment in prod`
- **Logs**: `show logs from nginx-pod in kube-system`
- **Describe**: `describe deployment/frontend in staging`
- **Scale**: `scale web-server to 5 replicas`
- **Status**: `get status of postgres pod`

### FluxCD

- `flux-reconcile kustomization/app in flux-system`
- `flux-status kustomization/app`

### Nodes

- `drain node worker-1`
- `cordon node worker-2`
- `top node worker-1`

## Tips

1. **Be specific**: Include resource type and namespace
   - Good: "restart api deployment in prod"
   - Bad: "restart api"

2. **Use full names**: Avoid pronouns
   - Good: "describe deployment api"
   - Bad: "describe it"

3. **Check previews**: Always review the command before typing "yes"

4. **Use /namespace**: Set a default to avoid repetition
   ```
   /namespace production
   restart api deployment
   ```

5. **Resume sessions**: Pick up where you left off
   ```bash
   python -m agent.cli --list-sessions
   python -m agent.cli --session <id>
   ```

## Next Steps

- Read full documentation: `docs/CHAT_INTERFACE.md`
- Configure namespaces: `org/namespaces.yaml`
- Review RBAC rules: `org/rbac-allowlist.yaml`
- Try different models with `--model` flag

## Troubleshooting

**Model takes long to load?**
```bash
# Use a smaller, faster model
python -m agent.cli --model mlx-community/Llama-3.2-1B-Instruct-4bit
```

**Command not recognized?**
- Check you included resource type: "deployment", "pod", etc.
- Include namespace: "in prod"
- Type `/help` for examples

**Want to start fresh?**
```bash
/clear    # Clear current session
```

## Example Session

```
$ python -m agent.cli --namespace production

Welcome to RAG-K8s Chat! Type '/help' for commands.

User: restart api deployment