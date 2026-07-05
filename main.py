import re
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field


app = FastAPI()


EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"


assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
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


class CreateAsset(BaseModel):
    serial_number: str = Field(min_length=1, strip_whitespace=True)
    model: str = Field(min_length=2, max_length=255, strip_whitespace=True)
    stock_available: int = Field(ge=0)
    status: Literal["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]


class CreateAllocation(BaseModel):
    asset_id: int
    employee_email: str = Field(min_length=1, strip_whitespace=True)
    allocated_quantity: int
    start_date: str
    duration_months: int = Field(ge=1, le=12)


def find_asset_by_id(asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            return asset

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Asset not found"
    )


@app.get("/assets", tags=["Assets"])
def get_assets(
    keyword: str = Query(default=None),
    status_filter: str = Query(default=None, alias="status"),
    min_stock: int = Query(default=None, ge=0)
):
    result = assets

    if keyword:
        result = [
            asset for asset in result
            if keyword.lower() in asset["serial_number"].lower()
            or keyword.lower() in asset["model"].lower()
        ]

    if status_filter:
        result = [
            asset for asset in result
            if asset["status"] == status_filter
        ]

    if min_stock is not None:
        result = [
            asset for asset in result
            if asset["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}", tags=["Assets"])
def get_asset_by_id(asset_id: int):
    return {
        "status": "success",
        "message": "Lay thong tin tai san thanh cong",
        "data": find_asset_by_id(asset_id)
    }


@app.post("/assets", status_code=status.HTTP_201_CREATED, tags=["Assets"])
def create_asset(asset: CreateAsset):
    for item in assets:
        if item["serial_number"] == asset.serial_number:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Serial number already exists"
            )

    new_asset = {
        "id": len(assets) + 1,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status
    }

    assets.append(new_asset)

    return {
        "status": "success",
        "message": "Tao tai san thiet bi thanh cong",
        "data": new_asset
    }


@app.put("/assets/{asset_id}", tags=["Assets"])
def update_asset(asset_id: int, asset: CreateAsset):
    asset_item = find_asset_by_id(asset_id)

    for item in assets:
        if item["serial_number"] == asset.serial_number and item["id"] != asset_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Serial number already exists"
            )

    asset_item["serial_number"] = asset.serial_number
    asset_item["model"] = asset.model
    asset_item["stock_available"] = asset.stock_available
    asset_item["status"] = asset.status

    return {
        "status": "success",
        "message": "Cap nhat tai san thiet bi thanh cong",
        "data": asset_item
    }


@app.delete("/assets/{asset_id}", tags=["Assets"])
def delete_asset(asset_id: int):
    asset = find_asset_by_id(asset_id)
    assets.remove(asset)

    return {
        "status": "success",
        "message": "Xoa tai san thiet bi thanh cong"
    }


@app.post("/allocations", status_code=status.HTTP_201_CREATED, tags=["Allocations"])
def create_allocation(allocation: CreateAllocation):
    asset = find_asset_by_id(allocation.asset_id)

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Asset is not ready"
        )

    if allocation.allocated_quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Allocated quantity must be greater than 0"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Asset stock is not enough"
        )

    if re.fullmatch(EMAIL_PATTERN, allocation.employee_email) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid employee email"
        )

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    new_allocation = {
        "id": len(allocations) + 1,
        "asset_id": allocation.asset_id,
        "employee_email": allocation.employee_email,
        "allocated_quantity": allocation.allocated_quantity,
        "start_date": allocation.start_date,
        "duration_months": allocation.duration_months
    }

    allocations.append(new_allocation)

    return {
        "status": "success",
        "message": "Cap phat thiet bi thanh cong",
        "data": new_allocation
    }


@app.get("/allocations", tags=["Allocations"])
def get_allocations():
    return {
        "status": "success",
        "message": "Lay danh sach lich su cap phat thanh cong",
        "data": allocations
    }