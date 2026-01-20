"""Session management with JSONL persistence for chat history."""

import json
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict


@dataclass
class ChatMessage:
    """Represents a single message in a chat session."""

    role: str  # "user", "assistant", or "system"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary for serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatMessage":
        """Create message from dictionary."""
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
            metadata=data.get("metadata", {})
        )


class ChatSession:
    """Manages a single chat session with message history."""

    def __init__(self, session_id: str = None, session_dir: Path = None):
        """
        Initialize a chat session.

        Args:
            session_id: Unique session identifier (generates new if None)
            session_dir: Directory to store session files (default: ~/.rag-k8s/sessions)
        """
        self.session_id = session_id or str(uuid.uuid4())
        self.session_dir = session_dir or Path.home() / ".rag-k8s" / "sessions"
        self.session_dir.mkdir(parents=True, exist_ok=True)

        self.messages: List[ChatMessage] = []
        self.metadata: Dict[str, Any] = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }

        # Load existing session if file exists
        if self.session_file.exists():
            self.load()

    @property
    def session_file(self) -> Path:
        """Get path to session JSONL file."""
        return self.session_dir / f"{self.session_id}.jsonl"

    def add_message(self, role: str, content: str, metadata: Dict[str, Any] = None) -> ChatMessage:
        """
        Add a message to the session and persist it.

        Args:
            role: Message role ("user", "assistant", or "system")
            content: Message content
            metadata: Optional metadata dictionary

        Returns:
            The created ChatMessage
        """
        message = ChatMessage(
            role=role,
            content=content,
            metadata=metadata or {}
        )

        self.messages.append(message)
        self.metadata["last_updated"] = datetime.now(timezone.utc).isoformat()

        # Append to JSONL file
        self._append_to_file(message)

        return message

    def get_recent_messages(self, limit: int = 10) -> List[ChatMessage]:
        """
        Get the most recent N messages.

        Args:
            limit: Maximum number of messages to return

        Returns:
            List of recent messages
        """
        return self.messages[-limit:] if len(self.messages) > limit else self.messages

    def get_context_for_llm(self, max_messages: int = 10) -> List[Dict[str, str]]:
        """
        Get recent messages formatted for LLM context.

        Args:
            max_messages: Maximum number of messages to include

        Returns:
            List of message dictionaries with role and content
        """
        recent = self.get_recent_messages(max_messages)
        return [{"role": msg.role, "content": msg.content} for msg in recent]

    def clear(self) -> None:
        """Clear all messages from the session and delete the file."""
        self.messages = []
        self.metadata["last_updated"] = datetime.now(timezone.utc).isoformat()

        if self.session_file.exists():
            self.session_file.unlink()

    def load(self) -> None:
        """Load session from JSONL file."""
        if not self.session_file.exists():
            return

        self.messages = []

        with open(self.session_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)

                    # Handle metadata lines
                    if "session_id" in data and "created_at" in data:
                        self.metadata.update(data)
                    else:
                        # Regular message
                        message = ChatMessage.from_dict(data)
                        self.messages.append(message)

                except json.JSONDecodeError:
                    continue  # Skip invalid lines

    def _append_to_file(self, message: ChatMessage) -> None:
        """Append a message to the JSONL file."""
        with open(self.session_file, "a", encoding="utf-8") as f:
            # Write metadata on first message
            if len(self.messages) == 1:
                metadata_line = {
                    "session_id": self.session_id,
                    **self.metadata
                }
                f.write(json.dumps(metadata_line) + "\n")

            # Write message
            f.write(json.dumps(message.to_dict()) + "\n")


class SessionManager:
    """Manages multiple chat sessions."""

    def __init__(self, session_dir: Path = None):
        """
        Initialize the session manager.

        Args:
            session_dir: Directory to store session files (default: ~/.rag-k8s/sessions)
        """
        self.session_dir = session_dir or Path.home() / ".rag-k8s" / "sessions"
        self.session_dir.mkdir(parents=True, exist_ok=True)

        self.current_session: Optional[ChatSession] = None

    def create_session(self) -> ChatSession:
        """
        Create a new chat session.

        Returns:
            New ChatSession instance
        """
        session = ChatSession(session_dir=self.session_dir)
        self.current_session = session
        return session

    def load_session(self, session_id: str) -> ChatSession:
        """
        Load an existing session.

        Args:
            session_id: Session ID to load

        Returns:
            Loaded ChatSession

        Raises:
            FileNotFoundError: If session file doesn't exist
        """
        session_file = self.session_dir / f"{session_id}.jsonl"
        if not session_file.exists():
            raise FileNotFoundError(f"Session {session_id} not found")

        session = ChatSession(session_id=session_id, session_dir=self.session_dir)
        self.current_session = session
        return session

    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        List all available sessions.

        Returns:
            List of session metadata dictionaries
        """
        sessions = []

        for session_file in self.session_dir.glob("*.jsonl"):
            try:
                # Read first line to get metadata
                with open(session_file, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    if first_line:
                        metadata = json.loads(first_line)
                        if "session_id" in metadata:
                            sessions.append({
                                "session_id": metadata["session_id"],
                                "created_at": metadata.get("created_at"),
                                "last_updated": metadata.get("last_updated"),
                                "file_path": str(session_file),
                            })
            except (json.JSONDecodeError, OSError):
                continue

        # Sort by last_updated, most recent first
        sessions.sort(key=lambda x: x.get("last_updated", ""), reverse=True)

        return sessions

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.

        Args:
            session_id: Session ID to delete

        Returns:
            True if deleted, False if not found
        """
        session_file = self.session_dir / f"{session_id}.jsonl"
        if session_file.exists():
            session_file.unlink()

            # Clear current session if it was deleted
            if self.current_session and self.current_session.session_id == session_id:
                self.current_session = None

            return True

        return False

    def get_or_create_session(self, session_id: str = None) -> ChatSession:
        """
        Get existing session or create new one.

        Args:
            session_id: Optional session ID to load

        Returns:
            ChatSession instance
        """
        if session_id:
            try:
                return self.load_session(session_id)
            except FileNotFoundError:
                pass

        return self.create_session()


# Demo
if __name__ == "__main__":
    """
    Demo usage:
        python -m agent.chat.session
    """
    print("=== Session Manager Demo ===\n")

    # Create session manager
    manager = SessionManager()

    # Create new session
    print("Creating new session...")
    session = manager.create_session()
    print(f"Session ID: {session.session_id}\n")

    # Add messages
    print("Adding messages...")
    session.add_message("user", "Hello! Can you help me restart the api deployment?")
    session.add_message("assistant", "Of course! I'll help you restart the api deployment. In which namespace?")
    session.add_message("user", "In the prod namespace")

    # Get context for LLM
    print("\nRecent context:")
    context = session.get_context_for_llm(max_messages=10)
    for msg in context:
        print(f"  {msg['role']}: {msg['content']}")

    # List sessions
    print("\n\nAvailable sessions:")
    sessions = manager.list_sessions()
    for s in sessions:
        print(f"  - {s['session_id']} (created: {s['created_at']})")

    print(f"\nSession saved to: {session.session_file}")
