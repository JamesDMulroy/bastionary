"""Run first-run setup by hand: python scripts/seed.py (from the repository root).

The server does this itself on an empty database; use this after an upgrade
that adds permissions or roles.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))

from seed import main  # noqa: E402

if __name__ == "__main__":
    asyncio.run(main())
