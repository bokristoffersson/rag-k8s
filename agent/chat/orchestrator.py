"""Chat orchestrator for routing and handling user messages."""

from typing import Dict, Any, Optional, Tuple
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent.chat.parser import NLParser
from agent.chat.planner import ChatPlanner
from agent.chat.session import ChatSession
from agent.tool import K8sExecTool


class ChatOrchestrator:
    """Orchestrates chat flow, routing, and command execution."""

    def __init__(
        self,
        session: ChatSession,
        default_namespace: str = "default",
        model_id: str = None,
        model=None,
        tokenizer=None
    ):
        """
        Initialize chat orchestrator.

        Args:
            session: Active chat session
            default_namespace: Default K8s namespace
            model_id: Model ID for LLM (optional)
            model: Pre-loaded model (optional, for shared mode)
            tokenizer: Pre-loaded tokenizer (optional, for shared mode)
        """
        self.session = session
        self.default_namespace = default_namespace

        # Initialize components
        self.parser = NLParser()
        self.chat_planner = ChatPlanner(model_id=model_id, model=model, tokenizer=tokenizer)
        self.k8s_tool = K8sExecTool()

        # Pending confirmation state
        self.pending_confirmation: Optional[Dict[str, Any]] = None

    def process_message(self, user_input: str) -> Dict[str, Any]:
        """
        Process a user message and return a response.

        Args:
            user_input: User's message

        Returns:
            Response dictionary with keys:
                - type: "text", "command_preview", "command_result", or "error"
                - content: Response content
                - metadata: Additional metadata
        """
        # Add user message to session
        self.session.add_message("user", user_input)

        # Check for system commands
        if user_input.startswith("/"):
            return self._handle_system_command(user_input)

        # Check if confirming/denying pending command
        if self.pending_confirmation:
            return self._handle_confirmation(user_input)

        # Classify intent: K8s command vs general Q&A
        if self.parser.is_k8s_command(user_input):
            return self._handle_k8s_command(user_input)
        else:
            return self._handle_general_question(user_input)

    def _handle_system_command(self, command: str) -> Dict[str, Any]:
        """Handle system commands like /help, /clear, etc."""
        cmd_lower = command.lower().strip()

        if cmd_lower == "/help":
            help_text = """
**Available Commands:**

**K8s Operations** (natural language):
- restart <resource> <name> in <namespace>
- show logs from <pod> in <namespace>
- describe <resource> <name> in <namespace>
- scale <resource> <name> to <replicas> in <namespace>
- get status of <resource> in <namespace>

**System Commands:**
- /help - Show this help message
- /clear - Clear current session history
- /sessions - List all sessions
- /namespace <ns> - Change default namespace
- /quit or /exit - Exit the chat

**Examples:**
- "restart api deployment in prod"
- "show logs from nginx-pod in kube-system"
- "what is a kubernetes deployment?"
            """.strip()

            response_msg = self.session.add_message("assistant", help_text)

            return {
                "type": "text",
                "content": help_text,
                "metadata": {"command": "help"}
            }

        elif cmd_lower == "/clear":
            self.session.clear()
            msg = "Session history cleared."
            self.session.add_message("system", msg)

            return {
                "type": "text",
                "content": msg,
                "metadata": {"command": "clear"}
            }

        elif cmd_lower.startswith("/namespace"):
            parts = cmd_lower.split(maxsplit=1)
            if len(parts) > 1:
                new_ns = parts[1].strip()
                self.default_namespace = new_ns
                msg = f"Default namespace changed to: {new_ns}"
            else:
                msg = f"Current default namespace: {self.default_namespace}"

            self.session.add_message("system", msg)

            return {
                "type": "text",
                "content": msg,
                "metadata": {"command": "namespace"}
            }

        elif cmd_lower == "/sessions":
            from agent.chat.session import SessionManager
            manager = SessionManager(session_dir=self.session.session_dir)
            sessions = manager.list_sessions()

            if not sessions:
                msg = "No sessions found."
            else:
                msg = "**Available Sessions:**\n\n"
                for s in sessions[:10]:  # Show last 10
                    session_id = s["session_id"][:8]  # Short ID
                    created = s.get("created_at", "unknown")[:19]
                    msg += f"- {session_id}... (created: {created})\n"

            self.session.add_message("system", msg)

            return {
                "type": "text",
                "content": msg,
                "metadata": {"command": "sessions", "sessions": sessions}
            }

        elif cmd_lower in ["/quit", "/exit"]:
            msg = "Goodbye!"
            self.session.add_message("system", msg)

            return {
                "type": "exit",
                "content": msg,
                "metadata": {"command": "exit"}
            }

        else:
            msg = f"Unknown command: {command}\nType /help for available commands."
            self.session.add_message("system", msg)

            return {
                "type": "error",
                "content": msg,
                "metadata": {"command": "unknown"}
            }

    def _handle_k8s_command(self, user_input: str) -> Dict[str, Any]:
        """Handle K8s command execution with confirmation."""
        # Parse natural language to payload
        payload = self.parser.parse(user_input, default_namespace=self.default_namespace)

        if not payload:
            msg = "I couldn't parse that as a K8s command. Could you rephrase?"
            self.session.add_message("assistant", msg)

            return {
                "type": "error",
                "content": msg,
                "metadata": {}
            }

        # Execute with confirmation constraint
        result = self.k8s_tool.execute(payload)

        # Check if awaiting confirmation
        if result.get("status") == "awaiting_confirmation":
            # Store pending confirmation
            self.pending_confirmation = {
                "payload": payload,
                "plan": result["plan"],
                "operation_id": result["operationId"]
            }

            # Format confirmation message
            plan = result["plan"]
            command = plan.get("command", "unknown command")
            summary = plan.get("summary", "Execute K8s operation")

            confirmation_msg = f"""
**Command Preview:**

```bash
{command}
```

**Summary:** {summary}

**Namespace:** {payload['namespace']}

Type `yes` to execute, `no` to cancel.
            """.strip()

            self.session.add_message("assistant", confirmation_msg, metadata={
                "type": "command_preview",
                "command": command,
                "operation_id": result["operationId"]
            })

            return {
                "type": "command_preview",
                "content": confirmation_msg,
                "metadata": {
                    "command": command,
                    "plan": plan,
                    "operation_id": result["operationId"]
                }
            }

        # Handle validation failure
        elif not result.get("validation", {}).get("valid", False):
            reasons = result["validation"].get("reasons", ["Unknown validation error"])
            error_msg = f"Command validation failed:\n" + "\n".join(f"- {r}" for r in reasons)

            self.session.add_message("assistant", error_msg, metadata={
                "type": "validation_error",
                "reasons": reasons
            })

            return {
                "type": "error",
                "content": error_msg,
                "metadata": {"validation": result["validation"]}
            }

        # Handle execution result (shouldn't normally reach here with confirm=True)
        else:
            return self._format_execution_result(result)

    def _handle_confirmation(self, user_input: str) -> Dict[str, Any]:
        """Handle yes/no confirmation for pending command."""
        response_lower = user_input.lower().strip()

        if response_lower in ["yes", "y", "confirm", "ok", "execute"]:
            # Execute the pending command
            payload = self.pending_confirmation["payload"]

            # Remove confirmation constraint
            payload["constraints"]["confirm"] = False

            # Execute
            result = self.k8s_tool.execute(payload)

            # Clear pending
            self.pending_confirmation = None

            # Format and return result
            return self._format_execution_result(result)

        elif response_lower in ["no", "n", "cancel", "abort"]:
            # Cancel execution
            cancel_msg = "Command cancelled."
            self.session.add_message("assistant", cancel_msg)

            self.pending_confirmation = None

            return {
                "type": "text",
                "content": cancel_msg,
                "metadata": {"cancelled": True}
            }

        else:
            # Invalid response
            msg = "Please respond with 'yes' to execute or 'no' to cancel."
            self.session.add_message("assistant", msg)

            return {
                "type": "text",
                "content": msg,
                "metadata": {}
            }

    def _format_execution_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Format execution result for display."""
        plan = result.get("plan", {})
        exec_result = result.get("result", {})

        command = plan.get("command", "unknown")
        exit_code = exec_result.get("code", -1)
        stdout = exec_result.get("stdoutDigest", "")
        stderr = exec_result.get("stderrDigest", "")

        if exit_code == 0:
            # Success
            response_msg = f"""
**Command executed successfully:**

```bash
{command}
```

**Output:**
```
{stdout if stdout else '(no output)'}
```
            """.strip()
        else:
            # Failure
            response_msg = f"""
**Command failed (exit code {exit_code}):**

```bash
{command}
```

**Error:**
```
{stderr if stderr else '(no error message)'}
```
            """.strip()

        self.session.add_message("assistant", response_msg, metadata={
            "type": "command_result",
            "exit_code": exit_code,
            "operation_id": result.get("operationId")
        })

        return {
            "type": "command_result",
            "content": response_msg,
            "metadata": {
                "command": command,
                "exit_code": exit_code,
                "operation_id": result.get("operationId")
            }
        }

    def _handle_general_question(self, user_input: str) -> Dict[str, Any]:
        """Handle general Q&A."""
        # Get conversation context
        context = self.session.get_context_for_llm(max_messages=10)

        # Generate response
        response = self.chat_planner.generate_response(
            user_input,
            conversation_history=context[:-1]  # Exclude current message
        )

        # Add to session
        self.session.add_message("assistant", response)

        return {
            "type": "text",
            "content": response,
            "metadata": {}
        }


# Demo
if __name__ == "__main__":
    """
    Demo usage:
        python -m agent.chat.orchestrator
    """
    print("=== Chat Orchestrator Demo ===\n")

    from agent.chat.session import ChatSession

    # Create session
    session = ChatSession()

    # Create orchestrator
    orchestrator = ChatOrchestrator(session, default_namespace="default")

    # Test commands
    test_inputs = [
        "restart api deployment in prod",
        "/help",
        "what is a kubernetes deployment?",
        "/namespace staging",
    ]

    for user_input in test_inputs:
        print(f"\n{'='*60}")
        print(f"User: {user_input}")
        print(f"{'='*60}")

        response = orchestrator.process_message(user_input)

        print(f"\nResponse Type: {response['type']}")
        print(f"\n{response['content']}")

        if response.get("metadata"):
            print(f"\nMetadata: {response['metadata']}")
