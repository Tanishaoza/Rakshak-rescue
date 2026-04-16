# # # """
# # # Flood Rescue Backend - FastAPI
# # # Run: uvicorn main:app --reload --host 0.0.0.0 --port 8000
# # # """
# python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# # """
# # Flood Rescue Backend - FastAPI
# # Run: uvicorn main:app --reload --host 0.0.0.0 --port 8000
# # """

# # from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
# # from fastapi.middleware.cors import CORSMiddleware
# # from pydantic import BaseModel
# # from typing import Optional
# # import asyncio
# # import uuid
# # from datetime import datetime

# # from database import db
# # from agents import information_agent, coordination_agent

# # app = FastAPI(title="Flood Rescue API")

# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["*"],
# #     allow_credentials=True,
# #     allow_methods=["*"],
# #     allow_headers=["*"],
# # )

# # # ─────────────────────────────────────────────────────────────
# # # WebSocket Manager
# # # ─────────────────────────────────────────────────────────────

# # class ConnectionManager:
# #     def __init__(self):
# #         self.active = {}

# #     async def connect(self, client_id: str, ws: WebSocket):
# #         await ws.accept()
# #         self.active[client_id] = ws
# #         print(f"[WS] Connected: {client_id}")

# #     def disconnect(self, client_id: str):
# #         self.active.pop(client_id, None)

# #     async def send_to(self, client_id: str, data: dict):
# #         ws = self.active.get(client_id)
# #         if ws:
# #             try:
# #                 await ws.send_json(data)
# #             except:
# #                 self.disconnect(client_id)

# #     async def broadcast(self, data: dict, tag: str = "dashboard"):
# #         dead = []
# #         for cid, ws in self.active.items():
# #             if cid.startswith(tag):
# #                 try:
# #                     await ws.send_json(data)
# #                 except:
# #                     dead.append(cid)
# #         for cid in dead:
# #             self.disconnect(cid)

# # manager = ConnectionManager()

# # # ─────────────────────────────────────────────────────────────
# # # Schemas
# # # ─────────────────────────────────────────────────────────────

# # class SOSRequest(BaseModel):
# #     victim_name: str
# #     phone: str
# #     latitude: float
# #     longitude: float
# #     address: Optional[str] = ""   # ✅ NEW FIELD
# #     severity_description: Optional[str] = ""
# #     battery_level: Optional[int] = None


# # class AlertStatusUpdate(BaseModel):
# #     alert_id: str
# #     status: str

# # # ─────────────────────────────────────────────────────────────
# # # Routes
# # # ─────────────────────────────────────────────────────────────

# # @app.get("/")
# # async def root():
# #     return {"status": "Flood Rescue API running"}


# # @app.post("/api/sos")
# # async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):

# #     alert_id = str(uuid.uuid4())[:8].upper()

# #     alert = {
# #         "alert_id": alert_id,
# #         "victim_name": payload.victim_name,
# #         "phone": payload.phone,
# #         "latitude": payload.latitude,
# #         "longitude": payload.longitude,
# #         "address": payload.address,   # ✅ STORE ADDRESS
# #         "severity_description": payload.severity_description,
# #         "battery_level": payload.battery_level,
# #         "status": "sos",
# #         "created_at": datetime.utcnow().isoformat(),
# #         "assigned_team": None,
# #         "eta_minutes": None,
# #         "route": None,
# #     }

# #     db["alerts"][alert_id] = alert

# #     background_tasks.add_task(process_alert, alert_id, alert)

# #     return {
# #         "success": True,
# #         "alert_id": alert_id,
# #         "message": "SOS received"
# #     }

# # # ─────────────────────────────────────────────────────────────
# # # MAIN PROCESS FLOW
# # # ─────────────────────────────────────────────────────────────

# # async def process_alert(alert_id: str, alert: dict):
# #     await asyncio.sleep(0.5)

# #     severity, nearby_workers = await information_agent(alert, db)
# #     db["alerts"][alert_id]["severity"] = severity

# #     # 🔥 SEND TO DASHBOARD (NOW INCLUDES ADDRESS)
# #     await manager.broadcast({
# #         "event": "new_alert",
# #         "alert": db["alerts"][alert_id],
# #     })

# #     worker = None

# #     if nearby_workers:
# #         worker = nearby_workers[0]
# #         worker["team_id"] = worker.get("team_id", str(uuid.uuid4())[:6])

# #         db["alerts"][alert_id]["assigned_team"] = worker
# #         db["alerts"][alert_id]["status"] = "en_route"

# #         await manager.send_to(f"victim_{alert['phone']}", {
# #             "event": "rescue_dispatched",
# #             "team_name": worker["name"],
# #             "eta_minutes": 5,
# #             "message": "🚑 Rescue team is on the way!"
# #         })
# #     else:
# #         return

# #     await asyncio.sleep(1)

# #     route_info = await coordination_agent(alert, worker)

# #     db["alerts"][alert_id]["eta_minutes"] = route_info["eta_minutes"]
# #     db["alerts"][alert_id]["route"] = route_info["route"]

# #     await manager.broadcast({
# #         "event": "alert_updated",
# #         "alert": db["alerts"][alert_id],
# #     })

# #     asyncio.create_task(simulate_team_movement(alert, worker))


# # # ─────────────────────────────────────────────────────────────
# # # TEAM MOVEMENT
# # # ─────────────────────────────────────────────────────────────

# # async def simulate_team_movement(alert: dict, team: dict):

# #     phone = alert["phone"]

# #     victim_lat = alert["latitude"]
# #     victim_lng = alert["longitude"]

# #     team_lat = team["latitude"]
# #     team_lng = team["longitude"]

# #     steps = 15

# #     lat_step = (victim_lat - team_lat) / steps
# #     lng_step = (victim_lng - team_lng) / steps

# #     for _ in range(steps):
# #         await asyncio.sleep(2)

# #         team_lat += lat_step
# #         team_lng += lng_step

# #         team["latitude"] = team_lat
# #         team["longitude"] = team_lng

# #         await manager.send_to(f"victim_{phone}", {
# #             "event": "team_location",
# #             "latitude": team_lat,
# #             "longitude": team_lng
# #         })

# #         await manager.broadcast({
# #             "event": "team_location",
# #             "team_id": team["team_id"],
# #             "latitude": team_lat,
# #             "longitude": team_lng
# #         })

# #     await manager.send_to(f"victim_{phone}", {
# #         "event": "rescued",
# #         "message": "✅ You have been rescued successfully"
# #     })

# #     db["alerts"][alert["alert_id"]]["status"] = "rescued"

# #     await manager.broadcast({
# #         "event": "alert_updated",
# #         "alert": db["alerts"][alert["alert_id"]],
# #     })


# # # ─────────────────────────────────────────────────────────────
# # # STATUS UPDATE
# # # ─────────────────────────────────────────────────────────────

# # @app.post("/api/alert/status")
# # async def update_alert_status(payload: AlertStatusUpdate):

# #     if payload.alert_id not in db["alerts"]:
# #         raise HTTPException(404, "Alert not found")

# #     alert = db["alerts"][payload.alert_id]
# #     alert["status"] = payload.status

# #     phone = alert["phone"]

# #     await manager.send_to(f"victim_{phone}", {
# #         "event": payload.status,
# #         "message": f"Status updated: {payload.status}"
# #     })

# #     await manager.broadcast({
# #         "event": "alert_updated",
# #         "alert": alert
# #     })

# #     return {"ok": True}


# # # ─────────────────────────────────────────────────────────────
# # # WEBSOCKETS
# # # ─────────────────────────────────────────────────────────────

# # @app.websocket("/ws/dashboard/{client_id}")
# # async def dashboard_ws(ws: WebSocket, client_id: str):

# #     cid = f"dashboard_{client_id}"
# #     await manager.connect(cid, ws)

# #     # ✅ NOW SEND ADDRESS ALSO
# #     await ws.send_json({
# #         "event": "init",
# #         "alerts": list(db["alerts"].values()),
# #         "teams": list(db["teams"].values()),
# #     })

# #     try:
# #         while True:
# #             await ws.receive_text()
# #     except WebSocketDisconnect:
# #         manager.disconnect(cid)


# # @app.websocket("/ws/victim/{phone}")
# # async def victim_ws(ws: WebSocket, phone: str):

# #     cid = f"victim_{phone}"
# #     await manager.connect(cid, ws)

# #     try:
# #         while True:
# #             await ws.receive_text()
# #     except WebSocketDisconnect:
# #         manager.disconnect(cid)





# from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import asyncio
# import uuid
# from datetime import datetime

# from database import db
# from agents import information_agent, coordination_agent

# app = FastAPI(title="Flood Rescue API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # ───────── WS MANAGER ─────────
# class ConnectionManager:
#     def __init__(self):
#         self.active = {}

#     async def connect(self, client_id: str, ws: WebSocket):
#         await ws.accept()
#         self.active[client_id] = ws
#         print(f"[WS] Connected: {client_id}")

#     def disconnect(self, client_id: str):
#         self.active.pop(client_id, None)

#     async def send_to(self, client_id: str, data: dict):
#         ws = self.active.get(client_id)
#         if ws:
#             try:
#                 await ws.send_json(data)
#             except:
#                 self.disconnect(client_id)

#     async def broadcast(self, data: dict, tag="dashboard"):
#         dead = []

#         for cid, ws in self.active.items():
#             if cid.startswith(tag):
#                 try:
#                     await ws.send_json(data)
#                 except:
#                     dead.append(cid)

#         for cid in dead:
#             self.disconnect(cid)


# manager = ConnectionManager()

# # ───────── SCHEMAS ─────────
# class SOSRequest(BaseModel):
#     victim_name: str
#     phone: str
#     latitude: float
#     longitude: float
#     address: Optional[str] = ""
#     severity_description: Optional[str] = ""
#     battery_level: Optional[int] = None


# class AlertStatusUpdate(BaseModel):
#     alert_id: str
#     status: str


# # ───────── SOS API ─────────
# @app.post("/api/sos")
# async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):

#     alert_id = str(uuid.uuid4())[:8]

#     alert = {
#         "alert_id": alert_id,
#         "victim_name": payload.victim_name,
#         "phone": payload.phone,
#         "latitude": float(payload.latitude),
#         "longitude": float(payload.longitude),
#         "address": payload.address or "",
#         "severity_description": payload.severity_description or "",
#         "battery_level": payload.battery_level,
#         "status": "sos",
#         "created_at": datetime.utcnow().isoformat(),
#         "assigned_team": None,
#         "eta_minutes": None,
#         "route": None,
#     }

#     db["alerts"][alert_id] = alert

#     background_tasks.add_task(process_alert, alert_id)

#     return {
#         "success": True,
#         "alert_id": alert_id,
#         "message": "SOS received"
#     }


# # ───────── ALERT PROCESSING ─────────
# async def process_alert(alert_id: str):

#     await asyncio.sleep(0.5)

#     alert = db["alerts"].get(alert_id)
#     if not alert:
#         return

#     severity, nearby_workers = await information_agent(alert, db)
#     alert["severity"] = severity

#     # 🔥 NEW ALERT TO DASHBOARD
#     await manager.broadcast({
#         "event": "new_alert",
#         "alert": alert
#     })

#     worker = None

#     # ───────── ASSIGN TEAM ─────────
#     if nearby_workers:
#         worker = nearby_workers[0]

#         worker["team_id"] = worker.get("team_id") or str(uuid.uuid4())

#         alert["assigned_team"] = {
#             "team_id": worker["team_id"],
#             "name": worker["name"],
#             "latitude": worker["latitude"],
#             "longitude": worker["longitude"],
#         }

#         alert["status"] = "en_route"

#         # 🔥 IMPORTANT EVENT FOR TRACKING SCREEN
#         await manager.broadcast({
#             "event": "assigned",
#             "alert": alert,
#             "team_name": worker["name"],
#             "eta_minutes": 5
#         })

#     await asyncio.sleep(1)

#     # ───────── ROUTE CALC ─────────
#     if worker:
#         route_info = await coordination_agent(alert, worker)
#         alert["eta_minutes"] = route_info.get("eta_minutes")
#         alert["route"] = route_info.get("route")

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })

#     asyncio.create_task(simulate_team_movement(alert, worker))


# # ───────── TEAM MOVEMENT ─────────
# async def simulate_team_movement(alert, team):

#     if not team:
#         return

#     phone = alert["phone"]

#     steps = 15

#     lat_step = (alert["latitude"] - team["latitude"]) / steps
#     lng_step = (alert["longitude"] - team["longitude"]) / steps

#     for _ in range(steps):
#         await asyncio.sleep(2)

#         team["latitude"] += lat_step
#         team["longitude"] += lng_step

#         await manager.broadcast({
#             "event": "team_location",
#             "team_id": team["team_id"],
#             "latitude": team["latitude"],
#             "longitude": team["longitude"]
#         })

#     # ───────── RESCUE COMPLETE ─────────
#     alert["status"] = "rescued"

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })


# # ───────── STATUS UPDATE ─────────
# @app.post("/api/alert/status")
# async def update_status(payload: AlertStatusUpdate):

#     alert = db["alerts"].get(payload.alert_id)

#     if not alert:
#         raise HTTPException(404, "Alert not found")

#     alert["status"] = payload.status

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })

#     return {"ok": True}


# # ───────── WEBSOCKET ─────────
# @app.websocket("/ws/dashboard/{client_id}")
# async def dashboard_ws(ws: WebSocket, client_id: str):

#     cid = f"dashboard_{client_id}"
#     await manager.connect(cid, ws)

#     await ws.send_json({
#         "event": "init",
#         "alerts": list(db["alerts"].values()),
#         "teams": list(db["teams"].values()),
#     })

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)

# this is latest code 
# from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import asyncio
# import uuid
# from datetime import datetime

# from database import db
# from agents import information_agent, coordination_agent

# app = FastAPI(title="Flood Rescue API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # ───────── WS MANAGER ─────────
# class ConnectionManager:
#     def __init__(self):
#         self.active = {}

#     async def connect(self, client_id: str, ws: WebSocket):
#         await ws.accept()
#         self.active[client_id] = ws
#         print(f"[WS] Connected: {client_id}")

#     def disconnect(self, client_id: str):
#         self.active.pop(client_id, None)

#     async def send_to(self, client_id: str, data: dict):
#         ws = self.active.get(client_id)
#         if ws:
#             try:
#                 await ws.send_json(data)
#             except:
#                 self.disconnect(client_id)

#     async def broadcast(self, data: dict, tag="dashboard"):
#         dead = []

#         for cid, ws in self.active.items():
#             if cid.startswith(tag):
#                 try:
#                     await ws.send_json(data)
#                 except:
#                     dead.append(cid)

#         for cid in dead:
#             self.disconnect(cid)


# manager = ConnectionManager()

# # ───────── SCHEMAS ─────────
# class SOSRequest(BaseModel):
#     victim_name: str
#     phone: str
#     latitude: float
#     longitude: float
#     address: Optional[str] = ""
#     severity_description: Optional[str] = ""
#     battery_level: Optional[int] = None


# class AlertStatusUpdate(BaseModel):
#     alert_id: str
#     status: str


# # ───────── SOS API ─────────
# @app.post("/api/sos")
# async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):

#     alert_id = str(uuid.uuid4())[:8]

#     alert = {
#         "alert_id": alert_id,
#         "victim_name": payload.victim_name,
#         "phone": payload.phone,
#         "latitude": float(payload.latitude),
#         "longitude": float(payload.longitude),
#         "address": payload.address or "",
#         "severity_description": payload.severity_description or "",
#         "battery_level": payload.battery_level,
#         "status": "sos",
#         "created_at": datetime.utcnow().isoformat(),
#         "assigned_team": None,
#         "eta_minutes": None,
#         "route": None,
#     }

#     db["alerts"][alert_id] = alert

#     background_tasks.add_task(process_alert, alert_id)

#     return {
#         "success": True,
#         "alert_id": alert_id,
#         "message": "SOS received"
#     }


# # ───────── ALERT PROCESSING (UNCHANGED LOGIC) ─────────
# async def process_alert(alert_id: str):

#     await asyncio.sleep(0.5)

#     alert = db["alerts"].get(alert_id)
#     if not alert:
#         return

#     severity, nearby_workers = await information_agent(alert, db)
#     alert["severity"] = severity

#     # 🔥 DASHBOARD UPDATE
#     await manager.broadcast({
#         "event": "new_alert",
#         "alert": alert
#     })

#     worker = None

#     # ───────── TEAM ASSIGNMENT (UNCHANGED LOGIC) ─────────
#     if nearby_workers:
#         worker = nearby_workers[0]

#         worker["team_id"] = worker.get("team_id") or str(uuid.uuid4())

#         alert["assigned_team"] = {
#             "team_id": worker["team_id"],
#             "name": worker["name"],
#             "latitude": worker["latitude"],
#             "longitude": worker["longitude"],
#         }

#         alert["status"] = "en_route"

#         # 🔥 DASHBOARD EVENT (UNCHANGED)
#         await manager.broadcast({
#             "event": "assigned",
#             "alert": alert,
#             "team_name": worker["name"],
#             "eta_minutes": 5
#         })

#         # 🔥 IMPORTANT FIX: SEND TO VICTIM SCREEN
#         await manager.send_to(
#             f"victim_{alert['phone']}",
#             {
#                 "event": "assigned",
#                 "team_name": worker["name"],
#                 "eta_minutes": 5
#             }
#         )

#     await asyncio.sleep(1)

#     # ───────── ROUTE CALC (UNCHANGED) ─────────
#     if worker:
#         route_info = await coordination_agent(alert, worker)
#         alert["eta_minutes"] = route_info.get("eta_minutes")
#         alert["route"] = route_info.get("route")

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })

#     # start movement
#     asyncio.create_task(simulate_team_movement(alert, worker))


# # ───────── TEAM MOVEMENT (UNCHANGED LOGIC + VICTIM FIX) ─────────
# async def simulate_team_movement(alert, team):

#     if not team:
#         return

#     steps = 15

#     lat_step = (alert["latitude"] - team["latitude"]) / steps
#     lng_step = (alert["longitude"] - team["longitude"]) / steps

#     for _ in range(steps):
#         await asyncio.sleep(2)

#         team["latitude"] += lat_step
#         team["longitude"] += lng_step

#         data = {
#             "event": "team_location",
#             "team_id": team["team_id"],
#             "latitude": team["latitude"],
#             "longitude": team["longitude"]
#         }

#         # dashboard
#         await manager.broadcast(data)

#         # 🔥 VICTIM TRACKING UPDATE (IMPORTANT FIX)
#         await manager.send_to(
#             f"victim_{alert['phone']}",
#             data
#         )

#     # ───────── RESCUE COMPLETE ─────────
#     alert["status"] = "rescued"

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })

#     await manager.send_to(
#         f"victim_{alert['phone']}",
#         {
#             "event": "rescued",
#             "message": "You are safe"
#         }
#     )


# # ───────── STATUS UPDATE ─────────
# @app.post("/api/alert/status")
# async def update_status(payload: AlertStatusUpdate):

#     alert = db["alerts"].get(payload.alert_id)

#     if not alert:
#         raise HTTPException(404, "Alert not found")

#     alert["status"] = payload.status

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })

#     return {"ok": True}


# # ───────── DASHBOARD WS ─────────
# @app.websocket("/ws/dashboard/{client_id}")
# async def dashboard_ws(ws: WebSocket, client_id: str):

#     cid = f"dashboard_{client_id}"
#     await manager.connect(cid, ws)

#     await ws.send_json({
#         "event": "init",
#         "alerts": list(db["alerts"].values()),
#         "teams": list(db["teams"].values()),
#     })

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)


# # ───────── VICTIM WS (🔥 REQUIRED FIX) ─────────
# @app.websocket("/ws/victim/{phone}")
# async def victim_ws(ws: WebSocket, phone: str):

#     cid = f"victim_{phone}"
#     await manager.connect(cid, ws)

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)

# from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import asyncio
# import uuid
# from datetime import datetime

# from database import db
# from agents import information_agent, coordination_agent

# app = FastAPI(title="Flood Rescue API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # ───────── WS MANAGER ─────────
# class ConnectionManager:
#     def __init__(self):
#         self.active = {}

#     async def connect(self, client_id: str, ws: WebSocket):
#         await ws.accept()
#         self.active[client_id] = ws

#     def disconnect(self, client_id: str):
#         self.active.pop(client_id, None)

#     async def send_to(self, client_id: str, data: dict):
#         ws = self.active.get(client_id)
#         if ws:
#             try:
#                 await ws.send_json(data)
#             except:
#                 self.disconnect(client_id)

#     async def broadcast(self, data: dict, tag="dashboard"):
#         dead = []
#         for cid, ws in self.active.items():
#             if cid.startswith(tag):
#                 try:
#                     await ws.send_json(data)
#                 except:
#                     dead.append(cid)

#         for cid in dead:
#             self.disconnect(cid)


# manager = ConnectionManager()

# # ───────── SCHEMAS ─────────
# class SOSRequest(BaseModel):
#     victim_name: str
#     phone: str
#     latitude: float
#     longitude: float
#     address: Optional[str] = ""
#     severity_description: Optional[str] = ""
#     battery_level: Optional[int] = None


# class AlertStatusUpdate(BaseModel):
#     alert_id: str
#     status: str
#     team_name: Optional[str] = None


# # ───────── SOS ─────────
# @app.post("/api/sos")
# async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):

#     alert_id = str(uuid.uuid4())[:8]

#     alert = {
#         "alert_id": alert_id,
#         "victim_name": payload.victim_name,
#         "phone": payload.phone,
#         "latitude": float(payload.latitude),
#         "longitude": float(payload.longitude),
#         "address": payload.address or "",
#         "status": "sos",
#         "created_at": datetime.utcnow().isoformat(),
#         "assigned_team": None,
#         "eta_minutes": None,
#         "route": None,
#     }

#     db["alerts"][alert_id] = alert

#     background_tasks.add_task(process_alert, alert_id)

#     return {"success": True, "alert_id": alert_id}


# # ───────── PROCESS ALERT (UNCHANGED CORE LOGIC) ─────────
# async def process_alert(alert_id: str):

#     await asyncio.sleep(0.5)

#     alert = db["alerts"].get(alert_id)
#     if not alert:
#         return

#     severity, nearby_workers = await information_agent(alert, db)
#     alert["severity"] = severity

#     await manager.broadcast({"event": "new_alert", "alert": alert})

#     worker = None

#     if nearby_workers:
#         worker = nearby_workers[0]

#         worker["team_id"] = worker.get("team_id") or str(uuid.uuid4())

#         alert["assigned_team"] = {
#             "team_id": worker["team_id"],
#             "name": worker["name"],
#             "latitude": worker["latitude"],
#             "longitude": worker["longitude"],
#         }

#         alert["status"] = "en_route"

#         await manager.broadcast({
#             "event": "assigned",
#             "alert": alert,
#             "team_name": worker["name"],
#             "eta_minutes": 5
#         })

#         # 👇 victim update (IMPORTANT)
#         await manager.send_to(
#             f"victim_{alert['phone']}",
#             {
#                 "event": "assigned",
#                 "team_name": worker["name"],
#                 "eta_minutes": 5
#             }
#         )

#     await asyncio.sleep(1)

#     if worker:
#         route_info = await coordination_agent(alert, worker)
#         alert["eta_minutes"] = route_info.get("eta_minutes")
#         alert["route"] = route_info.get("route")

#     await manager.broadcast({"event": "alert_updated", "alert": alert})

#     asyncio.create_task(simulate_team_movement(alert, worker))


# # ───────── TEAM MOVEMENT ─────────
# async def simulate_team_movement(alert, team):

#     if not team:
#         return

#     steps = 15

#     lat_step = (alert["latitude"] - team["latitude"]) / steps
#     lng_step = (alert["longitude"] - team["longitude"]) / steps

#     for _ in range(steps):
#         await asyncio.sleep(2)

#         team["latitude"] += lat_step
#         team["longitude"] += lng_step

#         data = {
#             "event": "team_location",
#             "team_id": team["team_id"],
#             "latitude": team["latitude"],
#             "longitude": team["longitude"]
#         }

#         await manager.broadcast(data)

#         await manager.send_to(f"victim_{alert['phone']}", data)

#     alert["status"] = "rescued"

#     await manager.broadcast({"event": "alert_updated", "alert": alert})

#     await manager.send_to(
#         f"victim_{alert['phone']}",
#         {"event": "rescued", "message": "You are safe"}
#     )


# # ───────── STATUS UPDATE (UPDATED FOR FORM FLOW) ─────────
# @app.post("/api/alert/status")
# async def update_status(payload: AlertStatusUpdate):

#     alert = db["alerts"].get(payload.alert_id)

#     if not alert:
#         raise HTTPException(404, "Alert not found")

#     alert["status"] = payload.status

#     # 👇 MANUAL TEAM ASSIGN FROM FORM
#     if payload.status == "assigned" and payload.team_name:
#         alert["assigned_team"] = {
#             "team_id": str(uuid.uuid4()),
#             "name": payload.team_name,
#             "latitude": alert["latitude"],
#             "longitude": alert["longitude"]
#         }

#         alert["eta_minutes"] = 5

#         await manager.send_to(
#             f"victim_{alert['phone']}",
#             {
#                 "event": "assigned",
#                 "team_name": payload.team_name,
#                 "eta_minutes": 5
#             }
#         )

#     await manager.broadcast({"event": "alert_updated", "alert": alert})

#     return {"ok": True}


# # ───────── WEBSOCKETS ─────────
# @app.websocket("/ws/dashboard/{client_id}")
# async def dashboard_ws(ws: WebSocket, client_id: str):

#     cid = f"dashboard_{client_id}"
#     await manager.connect(cid, ws)

#     await ws.send_json({
#         "event": "init",
#         "alerts": list(db["alerts"].values()),
#         "teams": list(db["teams"].values()),
#     })

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)


# @app.websocket("/ws/victim/{phone}")
# async def victim_ws(ws: WebSocket, phone: str):

#     cid = f"victim_{phone}"
#     await manager.connect(cid, ws)

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)



# from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import asyncio
# import uuid
# from datetime import datetime

# from database import db
# from agents import information_agent, coordination_agent

# app = FastAPI(title="Flood Rescue API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # ─────────────────────────────
# # WS MANAGER
# # ─────────────────────────────
# class ConnectionManager:
#     def __init__(self):
#         self.active = {}

#     async def connect(self, client_id: str, ws: WebSocket):
#         await ws.accept()
#         self.active[client_id] = ws

#     def disconnect(self, client_id: str):
#         self.active.pop(client_id, None)

#     async def send_to(self, client_id: str, data: dict):
#         ws = self.active.get(client_id)
#         if ws:
#             try:
#                 await ws.send_json(data)
#             except:
#                 self.disconnect(client_id)

#     async def broadcast(self, data: dict):
#         dead = []

#         for cid, ws in self.active.items():
#             try:
#                 await ws.send_json(data)
#             except:
#                 dead.append(cid)

#         for cid in dead:
#             self.disconnect(cid)


# manager = ConnectionManager()

# # ─────────────────────────────
# # SCHEMAS
# # ─────────────────────────────
# class SOSRequest(BaseModel):
#     victim_name: str
#     phone: str
#     latitude: float
#     longitude: float
#     address: Optional[str] = ""
#     severity_description: Optional[str] = ""
#     battery_level: Optional[int] = None


# class AlertStatusUpdate(BaseModel):
#     alert_id: str
#     status: str
#     team_name: Optional[str] = None
#     eta_minutes: Optional[int] = None


# # ─────────────────────────────
# # SOS CREATE
# # ─────────────────────────────
# @app.post("/api/sos")
# async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):

#     alert_id = str(uuid.uuid4())[:8]

#     alert = {
#         "alert_id": alert_id,
#         "victim_name": payload.victim_name,
#         "phone": payload.phone,
#         "latitude": float(payload.latitude),
#         "longitude": float(payload.longitude),
#         "address": payload.address or "",
#         "status": "sos",
#         "created_at": datetime.utcnow().isoformat(),
#         "assigned_team": None,
#         "eta_minutes": None,
#         "route": None,
#     }

#     db["alerts"][alert_id] = alert

#     background_tasks.add_task(process_alert, alert_id)

#     return {"success": True, "alert_id": alert_id}


# # ─────────────────────────────
# # PROCESS ALERT (AUTO FLOW)
# # ─────────────────────────────
# async def process_alert(alert_id: str):

#     await asyncio.sleep(0.5)

#     alert = db["alerts"].get(alert_id)
#     if not alert:
#         return

#     severity, nearby_workers = await information_agent(alert, db)
#     alert["severity"] = severity

#     await manager.broadcast({"event": "new_alert", "alert": alert})

#     worker = None

#     if nearby_workers:
#         worker = nearby_workers[0]

#         worker["team_id"] = worker.get("team_id") or str(uuid.uuid4())

#         eta = 5  # default auto ETA

#         alert["assigned_team"] = {
#             "team_id": worker["team_id"],
#             "name": worker["name"],
#             "latitude": worker["latitude"],
#             "longitude": worker["longitude"],
#         }

#         alert["status"] = "en_route"
#         alert["eta_minutes"] = eta

#         # dashboard update
#         await manager.broadcast({
#             "event": "assigned",
#             "alert": alert,
#             "team_name": worker["name"],
#             "eta_minutes": eta
#         })

#         # victim update
#         await manager.send_to(
#             f"victim_{alert['phone']}",
#             {
#                 "event": "assigned",
#                 "team_name": worker["name"],
#                 "eta_minutes": eta,
#                 "status": "assigned"
#             }
#         )

#     await asyncio.sleep(1)

#     if worker:
#         route_info = await coordination_agent(alert, worker)
#         alert["eta_minutes"] = route_info.get("eta_minutes", alert["eta_minutes"])
#         alert["route"] = route_info.get("route")

#     await manager.broadcast({"event": "alert_updated", "alert": alert})

#     asyncio.create_task(simulate_team_movement(alert, worker))


# # ─────────────────────────────
# # TEAM MOVEMENT SIMULATION
# # ─────────────────────────────
# async def simulate_team_movement(alert, team):

#     if not team:
#         return

#     steps = 15

#     lat_step = (alert["latitude"] - team["latitude"]) / steps
#     lng_step = (alert["longitude"] - team["longitude"]) / steps

#     for _ in range(steps):
#         await asyncio.sleep(2)

#         team["latitude"] += lat_step
#         team["longitude"] += lng_step

#         data = {
#             "event": "team_location",
#             "team_id": team["team_id"],
#             "latitude": team["latitude"],
#             "longitude": team["longitude"]
#         }

#         await manager.broadcast(data)
#         await manager.send_to(f"victim_{alert['phone']}", data)

#     alert["status"] = "rescued"
#     alert["eta_minutes"] = 0

#     await manager.broadcast({"event": "alert_updated", "alert": alert})

#     await manager.send_to(
#         f"victim_{alert['phone']}",
#         {
#             "event": "rescued",
#             "message": "You are safe now"
#         }
#     )


# # ─────────────────────────────
# # MANUAL STATUS UPDATE (YOUR FORM)
# # ─────────────────────────────
# @app.post("/api/alert/status")
# async def update_status(payload: AlertStatusUpdate):

#     alert = db["alerts"].get(payload.alert_id)

#     if not alert:
#         raise HTTPException(404, "Alert not found")

#     alert["status"] = payload.status

#     # ── TEAM ASSIGN / REROUTE ──
#     if payload.team_name:
#         alert["assigned_team"] = {
#             "team_id": str(uuid.uuid4()),
#             "name": payload.team_name,
#             "latitude": alert["latitude"],
#             "longitude": alert["longitude"]
#         }

#     # ── ETA UPDATE (IMPORTANT FIX) ──
#     if payload.eta_minutes is not None:
#         alert["eta_minutes"] = payload.eta_minutes

#     # ── SEND TO VICTIM ──
#     await manager.send_to(
#         f"victim_{alert['phone']}",
#         {
#             "event": "assigned",
#             "team_name": payload.team_name,
#             "eta_minutes": payload.eta_minutes,
#             "status": payload.status
#         }
#     )

#     await manager.broadcast({
#         "event": "alert_updated",
#         "alert": alert
#     })

#     return {"ok": True}


# # ─────────────────────────────
# # WEBSOCKETS
# # ─────────────────────────────
# @app.websocket("/ws/dashboard/{client_id}")
# async def dashboard_ws(ws: WebSocket, client_id: str):

#     cid = f"dashboard_{client_id}"
#     await manager.connect(cid, ws)

#     await ws.send_json({
#         "event": "init",
#         "alerts": list(db["alerts"].values()),
#         "teams": list(db["teams"].values()),
#     })

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)


# @app.websocket("/ws/victim/{phone}")
# async def victim_ws(ws: WebSocket, phone: str):

#     cid = f"victim_{phone}"
#     await manager.connect(cid, ws)

#     try:
#         while True:
#             await ws.receive_text()
#     except WebSocketDisconnect:
#         manager.disconnect(cid)


# from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import asyncio
# import uuid
# from datetime import datetime

# from database import db
# from agents import information_agent, coordination_agent

# app = FastAPI(title="Flood Rescue API")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# class ConnectionManager:
#     def __init__(self):
#         self.active = {}

#     async def connect(self, client_id: str, ws: WebSocket):
#         await ws.accept()
#         self.active[client_id] = ws

#     def disconnect(self, client_id: str):
#         self.active.pop(client_id, None)

#     async def send_to(self, client_id: str, data: dict):
#         ws = self.active.get(client_id)
#         if ws:
#             try:
#                 await ws.send_json(data)
#             except:
#                 self.disconnect(client_id)

#     async def broadcast(self, data: dict):
#         dead = []
#         for cid, ws in self.active.items():
#             try:
#                 await ws.send_json(data)
#             except:
#                 dead.append(cid)
#         for cid in dead:
#             self.disconnect(cid)

# manager = ConnectionManager()

# class SOSRequest(BaseModel):
#     victim_name: str
#     phone: str
#     latitude: float
#     longitude: float
#     address: Optional[str] = ""
#     severity_description: Optional[str] = ""
#     battery_level: Optional[int] = None

# class AlertStatusUpdate(BaseModel):
#     alert_id: str
#     status: str
#     team_name: Optional[str] = None
#     eta_minutes: Optional[int] = None
#     shelter_name: Optional[str] = None  # <--- NEW FIELD

# @app.post("/api/sos")
# async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):
#     alert_id = str(uuid.uuid4())[:8]
#     alert = {
#         "alert_id": alert_id,
#         "victim_name": payload.victim_name,
#         "phone": payload.phone,
#         "latitude": float(payload.latitude),
#         "longitude": float(payload.longitude),
#         "address": payload.address or "",
#         "status": "sos",
#         "created_at": datetime.utcnow().isoformat(),
#         "assigned_team": None,
#         "eta_minutes": None,
#         "destination_shelter": None, # <--- NEW FIELD
#         "route": None,
#     }
#     db["alerts"][alert_id] = alert
#     background_tasks.add_task(process_alert, alert_id)
#     return {"success": True, "alert_id": alert_id}

# async def process_alert(alert_id: str):
#     await asyncio.sleep(0.5)
#     alert = db["alerts"].get(alert_id)
#     if not alert: return
#     severity, nearby_workers = await information_agent(alert, db)
#     alert["severity"] = severity
#     await manager.broadcast({"event": "new_alert", "alert": alert})
#     worker = None
#     if nearby_workers:
#         worker = nearby_workers[0]
#         worker["team_id"] = worker.get("team_id") or str(uuid.uuid4())
#         eta = 5
#         alert["assigned_team"] = {
#             "team_id": worker["team_id"],
#             "name": worker["name"],
#             "latitude": worker["latitude"],
#             "longitude": worker["longitude"],
#         }
#         alert["status"] = "en_route"
#         alert["eta_minutes"] = eta
#         await manager.broadcast({"event": "assigned", "alert": alert, "team_name": worker["name"], "eta_minutes": eta})
#         await manager.send_to(f"victim_{alert['phone']}", {"event": "assigned", "team_name": worker["name"], "eta_minutes": eta, "status": "assigned"})

#     await asyncio.sleep(1)
#     if worker:
#         route_info = await coordination_agent(alert, worker)
#         alert["eta_minutes"] = route_info.get("eta_minutes", alert["eta_minutes"])
#         alert["route"] = route_info.get("route")
#     await manager.broadcast({"event": "alert_updated", "alert": alert})
#     asyncio.create_task(simulate_team_movement(alert, worker))

# async def simulate_team_movement(alert, team):
#     if not team: return
#     steps = 15
#     lat_step = (alert["latitude"] - team["latitude"]) / steps
#     lng_step = (alert["longitude"] - team["longitude"]) / steps
#     for _ in range(steps):
#         await asyncio.sleep(2)
#         team["latitude"] += lat_step
#         team["longitude"] += lng_step
#         data = {"event": "team_location", "team_id": team["team_id"], "latitude": team["latitude"], "longitude": team["longitude"]}
#         await manager.broadcast(data)
#         await manager.send_to(f"victim_{alert['phone']}", data)
#     alert["status"] = "rescued"
#     alert["eta_minutes"] = 0
#     await manager.broadcast({"event": "alert_updated", "alert": alert})
#     await manager.send_to(f"victim_{alert['phone']}", {"event": "rescued", "message": "You are safe now"})

# @app.post("/api/alert/status")
# async def update_status(payload: AlertStatusUpdate):
#     alert = db["alerts"].get(payload.alert_id)
#     if not alert: raise HTTPException(404, "Alert not found")
    
#     alert["status"] = payload.status
#     if payload.shelter_name:
#         alert["destination_shelter"] = payload.shelter_name # Store shelter

#     if payload.team_name:
#         alert["assigned_team"] = {"team_id": str(uuid.uuid4()), "name": payload.team_name, "latitude": alert["latitude"], "longitude": alert["longitude"]}

#     if payload.eta_minutes is not None:
#         alert["eta_minutes"] = payload.eta_minutes

#     await manager.send_to(f"victim_{alert['phone']}", {
#         "event": "assigned",
#         "team_name": payload.team_name,
#         "eta_minutes": payload.eta_minutes,
#         "status": payload.status,
#         "shelter_name": payload.shelter_name # Send to victim
#     })
#     await manager.broadcast({"event": "alert_updated", "alert": alert})
#     return {"ok": True}

# @app.websocket("/ws/dashboard/{client_id}")
# async def dashboard_ws(ws: WebSocket, client_id: str):
#     cid = f"dashboard_{client_id}"
#     await manager.connect(cid, ws)
#     await ws.send_json({"event": "init", "alerts": list(db["alerts"].values()), "teams": list(db["teams"].values())})
#     try:
#         while True: await ws.receive_text()
#     except WebSocketDisconnect: manager.disconnect(cid)

# @app.websocket("/ws/victim/{phone}")
# async def victim_ws(ws: WebSocket, phone: str):
#     cid = f"victim_{phone}"
#     await manager.connect(cid, ws)
#     try:
#         while True: await ws.receive_text()
#     except WebSocketDisconnect: manager.disconnect(cid)

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import asyncio
import uuid
from datetime import datetime
import math

from database import db
from agents import information_agent, coordination_agent

app = FastAPI(title="Flood Rescue API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================
# CONNECTION MANAGER
# ==============================

class ConnectionManager:
    def __init__(self):
        self.active = {}

    async def connect(self, client_id: str, ws: WebSocket):
        await ws.accept()
        self.active[client_id] = ws

    def disconnect(self, client_id: str):
        self.active.pop(client_id, None)

    async def send_to(self, client_id: str, data: dict):
        ws = self.active.get(client_id)
        if ws:
            try:
                await ws.send_json(data)
            except:
                self.disconnect(client_id)

    async def broadcast(self, data: dict):
        dead = []
        for cid, ws in self.active.items():
            try:
                await ws.send_json(data)
            except:
                dead.append(cid)

        for cid in dead:
            self.disconnect(cid)

manager = ConnectionManager()

# ==============================
# LKL STORAGE
# ==============================

lkl_users = {}

# ==============================
# MODELS
# ==============================

class SOSRequest(BaseModel):
    victim_name: str
    phone: str
    latitude: float
    longitude: float
    address: Optional[str] = ""
    severity_description: Optional[str] = ""
    battery_level: Optional[int] = None

class AlertStatusUpdate(BaseModel):
    alert_id: str
    status: str
    team_name: Optional[str] = None
    eta_minutes: Optional[int] = None
    shelter_name: Optional[str] = None

class LifePing(BaseModel):
    device_id: str
    latitude: float
    longitude: float
    battery: Optional[int] = None
    breadcrumbs: Optional[List[dict]] = []

# ==============================
# SOS API
# ==============================

@app.post("/api/sos")
async def receive_sos(payload: SOSRequest, background_tasks: BackgroundTasks):
    alert_id = str(uuid.uuid4())[:8]

    alert = {
        "alert_id": alert_id,
        "victim_name": payload.victim_name,
        "phone": payload.phone,
        "latitude": float(payload.latitude),
        "longitude": float(payload.longitude),
        "address": payload.address or "",
        "status": "sos",
        "created_at": datetime.utcnow().isoformat(),
        "assigned_team": None,
        "eta_minutes": None,
        "destination_shelter": None,
        "route": None,
    }

    db["alerts"][alert_id] = alert

    # 🔥 CRITICAL: ensure async task runs
    background_tasks.add_task(process_alert, alert_id)

    return {"success": True, "alert_id": alert_id}

# ==============================
# LKL API
# ==============================

@app.post("/api/life-ping")
async def life_ping(payload: LifePing):
    now = datetime.utcnow().isoformat()

    user = lkl_users.get(payload.device_id, {
        "device_id": payload.device_id,
        "breadcrumbs": []
    })

    user["latitude"] = payload.latitude
    user["longitude"] = payload.longitude
    user["battery"] = payload.battery
    user["last_seen"] = now

    if payload.breadcrumbs:
        combined = user["breadcrumbs"] + payload.breadcrumbs
        combined = sorted(combined, key=lambda x: x["ts"])[-20:]
        user["breadcrumbs"] = combined

    lkl_users[payload.device_id] = user
    return {"ok": True}

# ==============================
# USERS API
# ==============================

def format_last_seen(mins):
    if mins < 1:
        return "Just now"
    elif mins < 60:
        return f"{int(mins)} min ago"
    else:
        return f"{int(mins // 60)} hr ago"


@app.get("/api/users")
async def get_users():
    now = datetime.utcnow()
    result = []

    for u in lkl_users.values():
        last_seen_raw = u.get("last_seen")
        if not last_seen_raw:
            continue

        last_seen_dt = datetime.fromisoformat(last_seen_raw)
        mins = (now - last_seen_dt).total_seconds() / 60

        is_offline = mins > 5

        if mins < 5:
            risk = "LOW"
            risk_color = "green"
        elif mins < 20:
            risk = "MEDIUM"
            risk_color = "orange"
        else:
            risk = "HIGH"
            risk_color = "red"

        result.append({
            "device_id": u["device_id"],
            "latitude": u.get("latitude"),
            "longitude": u.get("longitude"),
            "last_seen": last_seen_raw,
            "last_lat": u.get("latitude"),
            "last_lng": u.get("longitude"),
            "last_seen_at": last_seen_raw,
            "last_seen_label": format_last_seen(mins),
            "is_offline": is_offline,
            "risk_level": risk,
            "risk_color": risk_color,
            "battery": u.get("battery"),
            "breadcrumbs": u.get("breadcrumbs", [])
        })

    return result

# ==============================
# 🚨 FIXED: DASHBOARD WEBSOCKET (MISSING BEFORE)
# ==============================

@app.websocket("/ws/dashboard/{client_id}")
async def dashboard_ws(websocket: WebSocket, client_id: str):
    await manager.connect(client_id, websocket)

    try:
        # 🔥 SEND INITIAL STATE (VERY IMPORTANT)
        await manager.send_to(client_id, {
            "event": "init",
            "alerts": list(db["alerts"].values()),
            "teams": []
        })

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        manager.disconnect(client_id)

# ==============================
# BLACKOUT ZONES (UNCHANGED)
# ==============================

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)

    a = math.sin(dLat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dLon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


@app.get("/api/blackout-zones")
async def blackout_zones():
    users = await get_users()

    offline_users = [u for u in users if u["is_offline"]]
    zones = []

    for u in offline_users:
        cluster = []

        for v in offline_users:
            dist = haversine(u["latitude"], u["longitude"], v["latitude"], v["longitude"])
            if dist <= 1:
                cluster.append(v)

        if len(cluster) >= 3:
            avg_lat = sum(p["latitude"] for p in cluster) / len(cluster)
            avg_lng = sum(p["longitude"] for p in cluster) / len(cluster)

            zones.append({
                "center": [avg_lat, avg_lng],
                "count": len(cluster)
            })

    return zones

# ==============================
# PROCESS ALERT (UNCHANGED LOGIC)
# ==============================

async def process_alert(alert_id: str):
    await asyncio.sleep(0.5)

    alert = db["alerts"].get(alert_id)
    if not alert:
        return

    severity, nearby_workers = await information_agent(alert, db)
    alert["severity"] = severity

    # 🔥 BROADCAST NEW ALERT
    await manager.broadcast({"event": "new_alert", "alert": alert})

    worker = None

    if nearby_workers:
        worker = nearby_workers[0]
        worker["team_id"] = worker.get("team_id") or str(uuid.uuid4())

        eta = 5

        alert["assigned_team"] = {
            "team_id": worker["team_id"],
            "name": worker["name"],
            "latitude": worker["latitude"],
            "longitude": worker["longitude"],
        }

        alert["status"] = "en_route"
        alert["eta_minutes"] = eta

        await manager.broadcast({
            "event": "assigned",
            "alert": alert,
            "team_name": worker["name"],
            "eta_minutes": eta,
            "shelter_name": alert.get("destination_shelter")
        })

        await manager.send_to(f"victim_{alert['phone']}", {
            "event": "assigned",
            "alert": alert,
            "team_name": worker["name"],
            "eta_minutes": eta,
            "shelter_name": alert.get("destination_shelter"),
            "status": "assigned"
        })

    await asyncio.sleep(1)

    if worker:
        route_info = await coordination_agent(alert, worker)
        alert["eta_minutes"] = route_info.get("eta_minutes", alert["eta_minutes"])
        alert["route"] = route_info.get("route")

    await manager.broadcast({"event": "alert_updated", "alert": alert})

    asyncio.create_task(simulate_team_movement(alert, worker))
