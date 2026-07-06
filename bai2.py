from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
import re

app = FastAPI()

assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

class Asset(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: str


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(..., gt=0)
    start_date: str
    duration_months: int

@app.post("/assets")
def create_asset(asset: Asset):

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    for a in assets:
        if a["serial_number"].lower() == asset.serial_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    new_asset = {
        "id": len(assets) + 1,
        **asset.model_dump()
    }

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
    keyword: str = Query(None),
    status: str = Query(None),
    min_stock: int = Query(None)
):

    result = assets

    if keyword:
        result = [
            a for a in result
            if keyword.lower() in a["serial_number"].lower()
            or keyword.lower() in a["model"].lower()
        ]

    if status:
        result = [
            a for a in result
            if a["status"] == status
        ]

    if min_stock is not None:
        result = [
            a for a in result
            if a["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            return a

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: Asset):

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    for a in assets:
        if (
            a["serial_number"].lower() == asset.serial_number.lower()
            and a["id"] != asset_id
        ):
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    for i, a in enumerate(assets):
        if a["id"] == asset_id:
            assets[i].update(asset.model_dump())
            return assets[i]

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for i, a in enumerate(assets):
        if a["id"] == asset_id:
            return assets.pop(i)

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )

@app.post("/allocations")
def create_allocation(allocation: Allocation):

    asset = None

    for a in assets:
        if a["id"] == allocation.asset_id:
            asset = a
            break

    if asset is None:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Asset is not ready"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Not enough stock available"
        )

    email_pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'

    if not re.match(email_pattern, allocation.employee_email):
        raise HTTPException(
            status_code=400,
            detail="Invalid email format"
        )

    if allocation.duration_months < 1 or allocation.duration_months > 12:
        raise HTTPException(
            status_code=400,
            detail="Duration must be between 1 and 12 months"
        )

    asset["stock_available"] -= allocation.allocated_quantity

    new_allocation = {
        "id": len(allocations) + 1,
        **allocation.model_dump()
    }

    allocations.append(new_allocation)

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations