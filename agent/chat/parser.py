"""Natural language parser for converting user input to k8s_exec payloads."""

import re
from typing import Dict, Any, Optional, Tuple


class NLParser:
    """Rule-based parser for natural language K8s commands."""

    # Intent keywords (order matters - check most specific first)
    INTENT_PATTERNS = [
        # GitHub Actions
        (["gh-run-watch", "watch run", "watch workflow run"], "gh-run-watch"),
        (["gh-run-list", "list runs", "list workflow runs"], "gh-run-list"),
        (["gh-run-view", "view run", "show run"], "gh-run-view"),
        (["gh-workflow-view", "view workflow", "show workflow"], "gh-workflow-view"),
        (["gh-pr-list", "list prs", "list pull requests"], "gh-pr-list"),
        (["gh-pr-view", "view pr", "show pr", "show pull request"], "gh-pr-view"),

        # Flux
        (["flux-reconcile", "reconcile", "sync flux"], "flux-reconcile"),
        (["flux-suspend", "suspend flux"], "flux-suspend"),
        (["flux-resume", "resume flux"], "flux-resume"),
        (["flux-status", "flux status"], "flux-status"),

        # K8s operations
        (["restart", "rollout restart", "rolling restart"], "restart"),
        (["diagnose", "debug", "troubleshoot"], "diagnose"),
        (["scale"], "scale"),
        (["logs", "log", "show logs"], "logs"),
        (["status", "get", "list"], "status"),
        (["describe", "details", "info"], "describe"),
        (["events"], "events"),
        (["top", "metrics", "usage"], "top"),
        (["cordon"], "cordon"),
        (["uncordon"], "uncordon"),
        (["drain"], "drain"),
        (["job-restart", "restart job"], "job-restart"),
        (["config-view", "view config", "show config"], "config-view"),
    ]

    # Resource keywords
    RESOURCE_PATTERNS = [
        (["deployment", "deploy", "deployments"], "deployment"),
        (["pod", "pods"], "pod"),
        (["statefulset", "statefulsets", "sts"], "statefulset"),
        (["node", "nodes"], "node"),
        (["service", "svc", "services"], "service"),
        (["namespace", "ns", "namespaces"], "namespace"),
        (["kustomization", "kustomizations", "ks"], "kustomization"),
        (["job", "jobs"], "job"),
        (["configmap", "cm", "configmaps"], "configmap"),
        (["workflow", "workflows"], "workflow"),
        (["pull-request", "pr", "pull request"], "pull-request"),
    ]

    # Common namespace aliases
    NAMESPACE_ALIASES = {
        "prod": "production",
        "dev": "development",
        "staging": "staging",
        "default": "default",
        "kube-system": "kube-system",
        "flux-system": "flux-system",
    }

    def parse(self, user_input: str, default_namespace: str = "default") -> Optional[Dict[str, Any]]:
        """
        Parse natural language input into k8s_exec payload.

        Args:
            user_input: Natural language command from user
            default_namespace: Default namespace if not specified

        Returns:
            Parsed payload dictionary or None if cannot parse
        """
        # Normalize input
        text = user_input.lower().strip()

        # Extract intent
        intent = self._extract_intent(text)
        if not intent:
            return None  # Cannot classify as K8s command

        # Extract resource type
        resource = self._extract_resource(text)
        if not resource:
            return None  # No resource type found

        # Extract namespace
        namespace = self._extract_namespace(text, default_namespace)

        # Extract resource name
        name = self._extract_name(text, resource)
        if not name:
            return None  # No name found

        # Extract selector (optional)
        selector = self._extract_selector(text)

        # Build payload
        payload = {
            "intent": intent,
            "resource": resource,
            "namespace": namespace,
            "name": name,
        }

        if selector:
            payload["selector"] = selector

        # Add confirmation constraint (always require confirmation for safety)
        payload["constraints"] = {
            "confirm": True,
            "dryRun": False
        }

        return payload

    def _extract_intent(self, text: str) -> Optional[str]:
        """Extract intent from text using keyword patterns."""
        for patterns, intent in self.INTENT_PATTERNS:
            for pattern in patterns:
                if pattern in text:
                    return intent
        return None

    def _extract_resource(self, text: str) -> Optional[str]:
        """Extract resource type from text using keyword patterns."""
        for patterns, resource in self.RESOURCE_PATTERNS:
            for pattern in patterns:
                # Use word boundaries to avoid partial matches
                if re.search(rf'\b{re.escape(pattern)}\b', text):
                    return resource
        return None

    def _extract_namespace(self, text: str, default: str) -> str:
        """Extract namespace from text, or return default."""
        # Look for explicit namespace markers
        namespace_patterns = [
            r'in\s+(?:namespace\s+)?([a-z0-9-]+)',
            r'namespace[:\s]+([a-z0-9-]+)',
            r'-n\s+([a-z0-9-]+)',
            r'--namespace[=\s]+([a-z0-9-]+)',
        ]

        for pattern in namespace_patterns:
            match = re.search(pattern, text)
            if match:
                ns = match.group(1)
                # Resolve alias
                return self.NAMESPACE_ALIASES.get(ns, ns)

        # Check if any namespace alias appears in text
        for alias, full_name in self.NAMESPACE_ALIASES.items():
            if re.search(rf'\b{re.escape(alias)}\b', text):
                return full_name

        return default

    def _extract_name(self, text: str, resource_type: str) -> Optional[str]:
        """Extract resource name from text."""
        # Common patterns:
        # - "restart api deployment"
        # - "restart the api deployment"
        # - "restart deployment/api"
        # - "logs from nginx-pod"

        # Try resource/name format first
        slash_match = re.search(rf'{re.escape(resource_type)}/([a-z0-9-]+)', text)
        if slash_match:
            return slash_match.group(1)

        # Extract potential names (alphanumeric with hyphens)
        # Look for names near resource type
        words = text.split()
        resource_words = [w for w in words if resource_type in w]

        if resource_words:
            # Find resource position
            try:
                idx = words.index(resource_words[0])
                # Check before and after
                for offset in [-1, 1, -2]:
                    check_idx = idx + offset
                    if 0 <= check_idx < len(words):
                        candidate = words[check_idx]
                        # Remove common noise words
                        candidate = candidate.strip('.,!?')
                        if self._is_valid_name(candidate):
                            return candidate
            except (ValueError, IndexError):
                pass

        # Fallback: look for any valid name pattern
        name_pattern = r'\b([a-z][a-z0-9-]{1,62})\b'
        matches = re.findall(name_pattern, text)

        # Filter out known keywords
        excluded = {'the', 'in', 'from', 'to', 'with', 'for', 'namespace',
                   'restart', 'logs', 'describe', 'get', 'deployment', 'pod',
                   'service', 'node', 'statefulset'}

        valid_names = [m for m in matches if m not in excluded]

        if valid_names:
            return valid_names[0]

        return None

    def _extract_selector(self, text: str) -> Optional[str]:
        """Extract label selector from text."""
        # Look for selector patterns
        selector_patterns = [
            r'selector[:\s]+([a-z0-9=,.-]+)',
            r'with\s+selector\s+([a-z0-9=,.-]+)',
            r'-l\s+([a-z0-9=,.-]+)',
            r'--selector[=\s]+([a-z0-9=,.-]+)',
        ]

        for pattern in selector_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)

        return None

    def _is_valid_name(self, name: str) -> bool:
        """Check if a string is a valid K8s resource name."""
        # K8s names: lowercase alphanumeric, hyphens, 1-63 chars
        # Must start with alphanumeric
        return bool(re.match(r'^[a-z0-9][a-z0-9-]{0,62}$', name))

    def is_k8s_command(self, user_input: str) -> bool:
        """
        Quick check if input looks like a K8s command.

        Args:
            user_input: User input text

        Returns:
            True if appears to be a K8s command, False otherwise
        """
        text = user_input.lower().strip()

        # Check for intent keywords
        intent = self._extract_intent(text)
        if not intent:
            return False

        # Check for resource keywords
        resource = self._extract_resource(text)
        if not resource:
            return False

        return True


# Demo
if __name__ == "__main__":
    """
    Demo usage:
        python -m agent.chat.parser
    """
    print("=== Natural Language Parser Demo ===\n")

    parser = NLParser()

    # Test examples
    test_inputs = [
        "restart the api deployment in prod",
        "show logs from nginx-pod in kube-system",
        "describe deployment/frontend in staging",
        "scale web-server deployment to 3 replicas in production",
        "get status of postgres pod in default",
        "drain node worker-1",
        "flux-reconcile kustomization/app in flux-system",
        "list workflow runs",
        # Non-K8s commands
        "hello how are you?",
        "what is kubernetes?",
    ]

    for user_input in test_inputs:
        print(f"Input: {user_input}")

        is_k8s = parser.is_k8s_command(user_input)
        print(f"  Is K8s command: {is_k8s}")

        if is_k8s:
            payload = parser.parse(user_input)
            if payload:
                print(f"  Parsed payload:")
                for key, value in payload.items():
                    print(f"    {key}: {value}")
            else:
                print("  Failed to parse")

        print()
