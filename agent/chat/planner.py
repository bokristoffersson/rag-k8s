"""Conversational LLM wrapper for general Q&A in the chat interface."""

from typing import List, Dict, Optional
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler, make_logits_processors


SYSTEM_PROMPT = """You are a helpful Kubernetes assistant. You can answer questions about Kubernetes,
explain concepts, and provide guidance on best practices.

When users ask about performing operations, explain what needs to be done but remind them they
can use natural language commands in this chat to execute operations directly.

Keep responses concise and focused. Use markdown formatting for code examples."""


class ChatPlanner:
    """Conversational LLM for general Q&A."""

    def __init__(self, model_id: str = None, model=None, tokenizer=None):
        """
        Initialize chat planner with MLX model.

        Args:
            model_id: Model ID to load (if model/tokenizer not provided)
            model: Pre-loaded model (for shared model mode)
            tokenizer: Pre-loaded tokenizer (for shared model mode)
        """
        if model is not None and tokenizer is not None:
            # Use pre-loaded model (shared mode)
            self.model = model
            self.tokenizer = tokenizer
            self.model_id = model_id or "pre-loaded"
        else:
            # Load model (standalone mode)
            if model_id is None:
                from agent.config import get_model_id
                model_id = get_model_id()
            print(f"Loading model for chat: {model_id}")
            self.model, self.tokenizer = load(model_id)
            self.model_id = model_id

    def generate_response(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        max_tokens: int = 512
    ) -> str:
        """
        Generate a conversational response.

        Args:
            user_message: The user's message
            conversation_history: Previous messages (list of {role, content} dicts)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated response text
        """
        # Build conversation prompt
        messages = conversation_history or []

        # Format as a conversation
        prompt_parts = [SYSTEM_PROMPT, ""]

        # Add conversation history
        for msg in messages:
            role = msg["role"]
            content = msg["content"]

            if role == "user":
                prompt_parts.append(f"User: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")

        # Add current user message
        prompt_parts.append(f"User: {user_message}")
        prompt_parts.append("Assistant:")

        prompt = "\n".join(prompt_parts)

        # Generate response with conversational settings
        sampler = make_sampler(
            temp=0.7,  # Some creativity for conversational responses
            top_p=0.9
        )
        logits_processors = make_logits_processors(repetition_penalty=1.1)

        response = generate(
            self.model,
            self.tokenizer,
            prompt=prompt,
            max_tokens=max_tokens,
            sampler=sampler,
            logits_processors=logits_processors,
            verbose=False,
        )

        # Clean up response
        response = response.strip()

        # Remove "Assistant:" prefix if present
        if response.startswith("Assistant:"):
            response = response[10:].strip()

        # Stop at next "User:" if present (shouldn't happen but safeguard)
        if "User:" in response:
            response = response.split("User:")[0].strip()

        return response

    def answer_question(
        self,
        question: str,
        context: str = "",
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Answer a question with optional context.

        Args:
            question: The user's question
            context: Optional context to help answer the question
            conversation_history: Previous messages

        Returns:
            Generated answer
        """
        # If context is provided, augment the question
        if context:
            augmented_question = f"{question}\n\nContext:\n{context}"
        else:
            augmented_question = question

        return self.generate_response(
            augmented_question,
            conversation_history=conversation_history,
            max_tokens=512
        )


# Demo
if __name__ == "__main__":
    """
    Demo usage:
        python -m agent.chat.planner
    """
    print("=== Chat Planner Demo ===\n")

    # Create planner
    planner = ChatPlanner()

    # Example conversation
    conversation = []

    # Question 1
    question1 = "What is a Kubernetes deployment?"
    print(f"User: {question1}")

    response1 = planner.generate_response(question1, conversation)
    print(f"Assistant: {response1}\n")

    # Update history
    conversation.append({"role": "user", "content": question1})
    conversation.append({"role": "assistant", "content": response1})

    # Question 2 (follow-up)
    question2 = "How do I restart one?"
    print(f"User: {question2}")

    response2 = planner.generate_response(question2, conversation)
    print(f"Assistant: {response2}\n")

    # Question with context
    context = """
    Kubernetes Deployments manage replica sets and enable declarative updates.
    To restart a deployment, use: kubectl rollout restart deployment/<name> -n <namespace>
    """

    question3 = "Give me an example command to restart a deployment named 'api' in the 'prod' namespace"
    print(f"\nUser: {question3}")

    response3 = planner.answer_question(question3, context=context)
    print(f"Assistant: {response3}")
