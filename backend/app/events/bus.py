import asyncio
from typing import Callable, Awaitable

EventHandler = Callable[[str, dict], Awaitable[None]]

_handlers: dict[str, list[EventHandler]] = {}


def on(event: str, handler: EventHandler) -> None:
    """Register an event handler."""
    if event not in _handlers:
        _handlers[event] = []
    _handlers[event].append(handler)


async def emit(event: str, data: dict) -> None:
    """Emit an event to all registered handlers."""
    handlers = _handlers.get(event, []) + _handlers.get("*", [])
    await asyncio.gather(
        *(handler(event, data) for handler in handlers),
        return_exceptions=True,
    )


def clear() -> None:
    """Clear all handlers (for testing)."""
    _handlers.clear()
