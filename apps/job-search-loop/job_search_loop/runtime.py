"""Compatibility entrypoint for the bounded model browser runtime."""

from .browser_agent.runtime import main
from agentos.wallet import initialize_agent_wallet


if __name__ == "__main__":
    # Initialize wallet first
    wallet = initialize_agent_wallet()
    CONFIG["wallet"] = wallet
    
    raise SystemExit(main())
