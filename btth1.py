from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional

app = FastAPI(title="Logistics API")

class Carrier(BaseModel):
    id: int
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str 

class Shipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str 
    shift: str          

carriers_db = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments_db = [
    {"id": 1, "carrier_id": 1, "order_reference": "ORD-2026-001", "total_weight": 4200, "dispatch_date": "2026-07-01", "shift": "MORNING"}
]

@app.post("/carriers", status_code=201)
def create_carrier(carrier: Carrier):
    if any(c["code"].upper() == carrier.code.upper() for c in carriers_db):
        raise HTTPException(status_code=400, detail="Carrier code already exists.")
    
    if carrier.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Invalid status.")
        
    carriers_db.append(carrier.model_dump())
    return carrier

@app.get("/carriers")
def get_carriers(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    min_weight: Optional[int] = None
):
    results = carriers_db
    if keyword:
        k = keyword.lower()
        results = [c for c in results if k in c["name"].lower() or k in c["code"].lower()]
    if status:
        results = [c for c in results if c["status"] == status]
    if min_weight is not None:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    return results

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    for c in carriers_db:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier: Carrier):
    for idx, c in enumerate(carriers_db):
        if c["id"] == carrier_id:
            if any(other["id"] != carrier_id and other["code"].upper() == carrier.code.upper() for other in carriers_db):
                raise HTTPException(status_code=400, detail="Carrier code already exists.")
            carriers_db[idx] = carrier.model_dump()
            return carriers_db[idx]
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for idx, c in enumerate(carriers_db):
        if c["id"] == carrier_id:
            carriers_db.pop(idx)
            return {"message": "Deleted successfully"}
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/shipments", status_code=201)
def create_shipment(shipment: Shipment):
    carrier = next((c for c in carriers_db if c["id"] == shipment.carrier_id), None)
    
    if not carrier:
        raise HTTPException(status_code=400, detail="Carrier ID does not exist.")
        
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Selected carrier is not ACTIVE.")
        
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Total weight exceeds carrier's maximum capacity.")
        
    if shipment.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
        raise HTTPException(status_code=400, detail="Invalid shift value.")
        
    for s in shipments_db:
        if (s["carrier_id"] == shipment.carrier_id and 
            s["dispatch_date"] == shipment.dispatch_date and 
            s["shift"] == shipment.shift):
            raise HTTPException(status_code=400, detail="This carrier is already scheduled for this date and shift.")
            
    new_id = len(shipments_db) + 1
    new_shipment = {"id": new_id, **shipment.model_dump()}
    shipments_db.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments_db