"""Gold Valley local document index: SQLite FTS5 + sqlite-vec hybrid search, served over MCP stdio.

Shared by plugins that bundle a copy (see scripts/sync_shared.py). Nothing here is plugin specific:
the plugin passes its name and notes folder when it starts the server.
"""

__version__ = "0.2.0"
