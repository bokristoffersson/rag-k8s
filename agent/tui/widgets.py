"""Custom widgets for the chat TUI."""

from textual.app import ComposeResult
from textual.containers import Container, VerticalScroll
from textual.widgets import Static, Input
from textual.message import Message
from rich.markdown import Markdown
from rich.syntax import Syntax
from rich.panel import Panel
from rich.text import Text


class ChatMessage(Static):
    """A single chat message widget."""

    def __init__(self, role: str, content: str, message_type: str = "text", **kwargs):
        """
        Initialize a chat message.

        Args:
            role: Message role ("user", "assistant", or "system")
            content: Message content
            message_type: Type of message ("text", "command_preview", "command_result", "error")
        """
        super().__init__(**kwargs)
        self.role = role
        self.content = content
        self.message_type = message_type

    def render(self):
        """Render the message with appropriate styling."""
        # Choose style based on role
        if self.role == "user":
            title = "You"
            border_style = "blue"
        elif self.role == "assistant":
            title = "Assistant"
            border_style = "green"
        else:  # system
            title = "System"
            border_style = "yellow"

        # Special styling for errors
        if self.message_type == "error":
            border_style = "red"

        # Render content as markdown for rich formatting
        try:
            rendered_content = Markdown(self.content)
        except Exception:
            # Fallback to plain text if markdown rendering fails
            rendered_content = Text(self.content)

        # Return as a panel
        return Panel(
            rendered_content,
            title=title,
            border_style=border_style,
            padding=(0, 1)
        )


class ChatHistory(VerticalScroll):
    """Scrollable container for chat messages."""

    def __init__(self, **kwargs):
        """Initialize chat history container."""
        super().__init__(**kwargs)
        self.messages = []

    def add_message(self, role: str, content: str, message_type: str = "text"):
        """
        Add a message to the history.

        Args:
            role: Message role
            content: Message content
            message_type: Type of message
        """
        message = ChatMessage(role, content, message_type)
        self.messages.append(message)
        self.mount(message)

        # Auto-scroll to bottom
        self.scroll_end(animate=False)

    def clear_messages(self):
        """Clear all messages from history."""
        for message in self.messages:
            message.remove()
        self.messages = []


class ChatInput(Input):
    """Custom input widget for chat messages."""

    class Submitted(Message):
        """Message sent when input is submitted."""

        def __init__(self, value: str):
            super().__init__()
            self.value = value

    def __init__(self, **kwargs):
        """Initialize chat input."""
        super().__init__(
            placeholder="Type a message... (e.g., 'restart api deployment in prod' or '/help')",
            **kwargs
        )

    async def action_submit(self):
        """Handle input submission."""
        value = self.value
        if value.strip():
            # Post submitted message
            self.post_message(self.Submitted(value))
            # Clear input
            self.value = ""


class StatusBar(Static):
    """Status bar showing session info."""

    def __init__(self, **kwargs):
        """Initialize status bar."""
        super().__init__(**kwargs)
        self.session_id = ""
        self.namespace = "default"
        self.model = ""

    def update_status(self, session_id: str = None, namespace: str = None, model: str = None):
        """
        Update status bar information.

        Args:
            session_id: Current session ID
            namespace: Current namespace
            model: Model name
        """
        if session_id:
            self.session_id = session_id
        if namespace:
            self.namespace = namespace
        if model:
            self.model = model

        self.update_content()

    def update_content(self):
        """Update the status bar content."""
        # Format status text
        session_short = self.session_id[:8] if self.session_id else "none"
        status_text = f"Session: {session_short}... | Namespace: {self.namespace}"

        if self.model:
            model_short = self.model.split("/")[-1] if "/" in self.model else self.model
            status_text += f" | Model: {model_short}"

        status_text += " | Press Ctrl+C to quit, /help for commands"

        self.update(Text(status_text, style="dim"))


# Export all widgets
__all__ = [
    "ChatMessage",
    "ChatHistory",
    "ChatInput",
    "StatusBar",
]
