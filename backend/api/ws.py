from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.core.task_manager import ws_manager, task_manager

router = APIRouter()

@router.websocket("/api/ws/events")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            try:
                data = await websocket.receive_json()
            except ValueError:
                continue
            if not isinstance(data, dict):
                continue
            # Handle incoming messages from clients, such as confirmations
            if data.get("type") == "provide_confirmation":
                payload = data.get("payload") or {}
                task_id = payload.get("task_id") if isinstance(payload, dict) else None
                confirmed = bool(payload.get("confirmed", False)) if isinstance(payload, dict) else False
                if task_id:
                    await task_manager.provide_confirmation(task_id, confirmed)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"[WS] Connection error: {e}")
    finally:
        ws_manager.disconnect(websocket)
