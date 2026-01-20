"""CLI entry point for RAG-K8s chat interface."""

import sys
from pathlib import Path
import argparse

sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.tui.app import run_chat
from agent.chat.session import SessionManager


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="RAG-K8s Terminal Chat Interface",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start a new chat session
  python -m agent.cli

  # Start with a specific namespace
  python -m agent.cli --namespace production

  # Load an existing session
  python -m agent.cli --session abc123def

  # List all sessions
  python -m agent.cli --list-sessions

  # Use a different model
  python -m agent.cli --model mlx-community/Llama-3.2-3B-Instruct-4bit

Commands in the chat:
  /help          - Show available commands
  /clear         - Clear current session history
  /sessions      - List all sessions
  /namespace <ns> - Change default namespace
  /quit or /exit - Exit the chat

Natural language examples:
  "restart api deployment in prod"
  "show logs from nginx-pod in kube-system"
  "describe deployment/frontend in staging"
  "what is a kubernetes deployment?"
        """,
    )

    parser.add_argument(
        "--session",
        "-s",
        type=str,
        default=None,
        help="Load existing session by ID",
    )

    parser.add_argument(
        "--namespace",
        "-n",
        type=str,
        default="default",
        help="Default Kubernetes namespace (default: default)",
    )

    parser.add_argument(
        "--model",
        "-m",
        type=str,
        default=None,
        help="Model ID to use (default: from config)",
    )

    parser.add_argument(
        "--list-sessions",
        "-l",
        action="store_true",
        help="List all available sessions and exit",
    )

    args = parser.parse_args()

    # Handle list sessions
    if args.list_sessions:
        manager = SessionManager()
        sessions = manager.list_sessions()

        if not sessions:
            print("No sessions found.")
            return

        print("Available sessions:\n")
        print(f"{'Session ID':<40} {'Created':<20} {'Last Updated':<20}")
        print("-" * 80)

        for session in sessions:
            session_id = session["session_id"]
            created = session.get("created_at", "unknown")[:19]
            updated = session.get("last_updated", "unknown")[:19]
            print(f"{session_id:<40} {created:<20} {updated:<20}")

        print(f"\nTotal: {len(sessions)} session(s)")
        print("\nTo load a session: python -m agent.cli --session <session_id>")
        return

    # Validate session if provided
    if args.session:
        manager = SessionManager()
        session_file = manager.session_dir / f"{args.session}.jsonl"

        if not session_file.exists():
            print(f"Error: Session '{args.session}' not found.")
            print("\nAvailable sessions:")

            sessions = manager.list_sessions()
            for session in sessions[:5]:
                session_id = session["session_id"][:8]
                created = session.get("created_at", "unknown")[:19]
                print(f"  - {session_id}... (created: {created})")

            sys.exit(1)

    # Run the chat TUI
    try:
        run_chat(
            session_id=args.session,
            namespace=args.namespace,
            model_id=args.model,
        )
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
