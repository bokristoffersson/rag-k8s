"""Main Textual chat application."""

import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Header, Footer
from textual.binding import Binding

from agent.tui.widgets import ChatHistory, ChatInput, StatusBar
from agent.chat.session import ChatSession, SessionManager
from agent.chat.orchestrator import ChatOrchestrator


class ChatApp(App):
    """Terminal chat application for K8s agent."""

    CSS = """
    Screen {
        layout: grid;
        grid-size: 1 3;
        grid-rows: 1fr auto auto;
    }

    ChatHistory {
        height: 1fr;
        border: solid $primary;
        padding: 1;
    }

    ChatInput {
        dock: bottom;
        width: 100%;
        margin: 1 0;
    }

    StatusBar {
        dock: bottom;
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 1;
    }

    ChatMessage {
        margin: 0 0 1 0;
    }
    """

    BINDINGS = [
        Binding("ctrl+c", "quit", "Quit", priority=True),
        Binding("ctrl+l", "clear_history", "Clear", show=True),
    ]

    def __init__(
        self,
        session_id: str = None,
        namespace: str = "default",
        model_id: str = None,
        **kwargs
    ):
        """
        Initialize the chat app.

        Args:
            session_id: Existing session ID to load (creates new if None)
            namespace: Default K8s namespace
            model_id: Model ID for LLM
        """
        super().__init__(**kwargs)

        self.namespace = namespace
        self.model_id = model_id

        # Initialize session
        self.session_manager = SessionManager()
        self.session = self.session_manager.get_or_create_session(session_id)

        # Initialize orchestrator (will be done after model loading)
        self.orchestrator = None

        # Processing flag
        self.processing = False

    def compose(self) -> ComposeResult:
        """Compose the app layout."""
        yield Header(show_clock=True)
        yield ChatHistory(id="chat-history")
        yield ChatInput(id="chat-input")
        yield StatusBar(id="status-bar")
        yield Footer()

    async def on_mount(self) -> None:
        """Handle app mount."""
        # Get widgets
        self.history = self.query_one("#chat-history", ChatHistory)
        self.input_widget = self.query_one("#chat-input", ChatInput)
        self.status_bar = self.query_one("#status-bar", StatusBar)

        # Update status bar
        self.status_bar.update_status(
            session_id=self.session.session_id,
            namespace=self.namespace,
            model=self.model_id or "loading..."
        )

        # Show welcome message
        self.history.add_message(
            "system",
            "Welcome to RAG-K8s Chat! Type '/help' for commands or ask questions about Kubernetes.",
            "text"
        )

        # Load existing session history
        if self.session.messages:
            for msg in self.session.messages:
                self.history.add_message(
                    msg.role,
                    msg.content,
                    msg.metadata.get("type", "text")
                )

        # Initialize orchestrator in background
        asyncio.create_task(self._init_orchestrator())

        # Focus on input
        self.input_widget.focus()

    async def _init_orchestrator(self):
        """Initialize the orchestrator with model loading."""
        # Show loading message
        self.status_bar.update_status(model="Loading model...")

        # Load model in background (this might take a moment)
        await asyncio.get_event_loop().run_in_executor(
            None,
            self._load_orchestrator
        )

        # Update status
        model_display = self.model_id or "default"
        self.status_bar.update_status(model=model_display)

    def _load_orchestrator(self):
        """Load the orchestrator (runs in thread pool)."""
        from agent.config import get_model_id

        model_id = self.model_id or get_model_id()

        # Create orchestrator (this loads the model)
        self.orchestrator = ChatOrchestrator(
            session=self.session,
            default_namespace=self.namespace,
            model_id=model_id
        )

    async def on_chat_input_submitted(self, message: ChatInput.Submitted) -> None:
        """Handle user input submission."""
        if self.processing:
            return  # Ignore if already processing

        user_input = message.value.strip()
        if not user_input:
            return

        # Check if orchestrator is ready
        if not self.orchestrator:
            self.history.add_message(
                "system",
                "Model is still loading, please wait...",
                "text"
            )
            return

        # Mark as processing
        self.processing = True

        # Add user message to history
        self.history.add_message("user", user_input, "text")

        # Check for exit command
        if user_input.lower() in ["/quit", "/exit"]:
            self.exit()
            return

        # Process message in background
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                self.orchestrator.process_message,
                user_input
            )

            # Handle response based on type
            if response["type"] == "exit":
                self.exit()
                return

            # Update namespace if changed
            if response.get("metadata", {}).get("command") == "namespace":
                self.namespace = self.orchestrator.default_namespace
                self.status_bar.update_status(namespace=self.namespace)

            # Add response to history
            self.history.add_message(
                "assistant",
                response["content"],
                response["type"]
            )

        except Exception as e:
            # Handle errors
            error_msg = f"Error: {str(e)}"
            self.history.add_message("system", error_msg, "error")

        finally:
            # Reset processing flag
            self.processing = False

            # Refocus input
            self.input_widget.focus()

    def action_clear_history(self) -> None:
        """Clear chat history (Ctrl+L)."""
        if self.orchestrator:
            # Clear session
            self.session.clear()

            # Clear UI
            self.history.clear_messages()

            # Show confirmation
            self.history.add_message(
                "system",
                "Chat history cleared.",
                "text"
            )

            # Refocus input
            self.input_widget.focus()

    def action_quit(self) -> None:
        """Quit the application (Ctrl+C)."""
        self.exit()


def run_chat(
    session_id: str = None,
    namespace: str = "default",
    model_id: str = None
):
    """
    Run the chat TUI.

    Args:
        session_id: Existing session ID to load
        namespace: Default K8s namespace
        model_id: Model ID for LLM
    """
    app = ChatApp(
        session_id=session_id,
        namespace=namespace,
        model_id=model_id
    )

    app.run()


# Demo
if __name__ == "__main__":
    """
    Run the chat app:
        python -m agent.tui.app
    """
    run_chat()
