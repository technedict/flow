from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.realtime.manager import manager

router = APIRouter()


@router.websocket("/ws/tasks/{flow_id}")
async def websocket_tasks(websocket: WebSocket, flow_id: str):
    await manager.connect(flow_id, websocket)
    try:
        while True:
            # Keep connection alive, listen for pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(flow_id, websocket)
