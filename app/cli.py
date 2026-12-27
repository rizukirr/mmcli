import asyncio
import sys

from app import command_manager, download


async def _async_main():
    """Parse arguments, run the download, and exit 1 if any item failed."""
    args = command_manager()
    results = await download(args)
    if results is None:
        return
    items = results if isinstance(results, list) else [results]
    if not all(item["success"] for item in items):
        sys.exit(1)


def main():
    """CLI entry point: run the async download pipeline."""
    try:
        asyncio.run(_async_main())
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:  # noqa: BLE001
        print(f"Error: {e}")
        sys.exit(1)
