"""Allow ``python -m dirsum`` to work as an entry point."""

from .cli import main

raise SystemExit(main())
