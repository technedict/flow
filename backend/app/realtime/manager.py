from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, flow_id: str, websocket: WebSocket):
        await websocket.accept()
        if flow_id not in self.active_connections:
            self.active_connections[flow_id] = []
        self.active_connections[flow_id].append(websocket)

    def disconnect(self, flow_id: str, websocket: WebSocket):
        if flow_id in self.active_connections:
            self.active_connections[flow_id].remove(websocket)
            if not self.active_connections[flow_id]:
                del self.active_connections[flow_id]

    async def broadcast(self, flow_id: str, message: dict):
        if flow_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[flow_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append(connection)
            for conn in disconnected:
                self.disconnect(flow_id, conn)


manager = ConnectionManager()
