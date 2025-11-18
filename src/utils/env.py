"""Environment and API key utilities for CoverLetterAI.

Provides functions for validating OpenAI API keys and managing environment variables
for CLI usage. The web UI uses BYOK (Bring Your Own Key) mode and doesn't rely on
environment variables.
"""

import os
from typing import Tuple, Optional


def validate_openai_key(api_key: str) -> Tuple[bool, str]:
    """Validate an OpenAI API key by making a test call.

    Args:
        api_key: The OpenAI API key to validate

    Returns:
        Tuple of (is_valid, message)
    """
    if not api_key or not api_key.startswith("sk-"):
        return False, "Invalid key format (should start with 'sk-')"

    try:
        import openai
        from openai import OpenAI

        # Test the key with a minimal API call
        client = OpenAI(api_key=api_key)
        client.models.list()

        return True, "✅ Valid API key"
    except openai.AuthenticationError:
        return False, "❌ Invalid API key - authentication failed"
    except Exception as e:
        return False, f"❌ Error validating key: {str(e)}"


def get_env_api_key() -> Optional[str]:
    """Get OPENAI_API_KEY from environment variables (for CLI usage).

    This is only used by the CLI (main.py). The web UI uses BYOK mode.

    Returns:
        The API key from environment, or None if not set
    """
    from dotenv import load_dotenv
    load_dotenv()

    return os.environ.get("OPENAI_API_KEY")


def validate_env_vars() -> bool:
    """Validate that required environment variables are set (for CLI usage).

    This is only used by the CLI (main.py). The web UI uses BYOK mode.

    Returns:
        True if API key is set, False otherwise
    """
    api_key = get_env_api_key()
    if not api_key:
        print("❌ Error: OPENAI_API_KEY environment variable is not set")
        print("Please set it in your .env file or export it:")
        print("  export OPENAI_API_KEY=your_key_here")
        return False

    return True