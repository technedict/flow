from app.events import bus
from app.realtime.manager import manager


async def broadcast_to_websocket(event: str, data: dict) -> None:
    """Broadcast task events to WebSocket connections."""
    flow_id = data.get("flow_id")
    if flow_id:
        await manager.broadcast(flow_id, {"type": event, "data": data})


def register_handlers() -> None:
    """Register all event handlers. Call once at app startup."""
    bus.on("task.created", broadcast_to_websocket)
    bus.on("task.updated", broadcast_to_websocket)
    bus.on("task.transitioned", broadcast_to_websocket)
    bus.on("task.assigned", broadcast_to_websocket)
    bus.on("task.claimed", broadcast_to_websocket)
