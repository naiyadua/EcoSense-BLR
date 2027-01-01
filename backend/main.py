# EcoSense BLR - Main FastAPI Application
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi import UploadFile, File, HTTPException
from backend.ai_classifier import classify_waste
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.simulator import (
    get_all_bins,
    add_waste,
    empty_bin
)

from backend.forecasting import forecast_fill_level
from backend.collection_policy import compare_policies
from backend.routing import optimize_route


app = FastAPI(
    title="EcoSense BLR API",
    description=(
        "Intelligent Waste Segregation "
        "and Smart Collection System"
    ),
    version="2.0.0"
)


# CORS configuration for frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request models
class WasteDrop(BaseModel):
    amount: int = Field(gt=0)


class CitizenReport(BaseModel):
    bin_id: str
    area: str
    description: str


# Temporary in-memory citizen reports
citizen_reports = []


VALID_POLICIES = [
    "Fixed Daily",
    "Alternate Day",
    "Threshold",
    "Forecast Based"
]


# --------------------------------------------------
# HOME AND HEALTH
# --------------------------------------------------

@app.get("/")
def home():
    frontend_file = Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    return FileResponse(frontend_file)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "EcoSense BLR"
    }


# --------------------------------------------------
# SMART BIN MONITORING
# --------------------------------------------------

@app.get("/api/bins")
def get_bins():
    all_bins = get_all_bins()

    return {
        "total_bins": len(all_bins),
        "bins": all_bins
    }


@app.post("/api/bins/{bin_id}/drop")
def simulate_waste_drop(bin_id: str, drop: WasteDrop):
    updated_bin = add_waste(bin_id, drop.amount)

    if updated_bin is None:
        raise HTTPException(
            status_code=404,
            detail="Bin not found"
        )

    return {
        "message": "Waste added successfully",
        "updated_bin": updated_bin
    }


# --------------------------------------------------
# WASTE FILL FORECASTING
# --------------------------------------------------

@app.get("/api/forecast")
def get_forecasts():
    all_bins = get_all_bins()

    results = []

    for bin_data in all_bins:
        forecast = forecast_fill_level(
            bin_data["fill_level"]
        )

        results.append({
            "bin_id": bin_data["bin_id"],
            "area": bin_data["area"],
            **forecast
        })

    return {
        "forecast_hours": 24,
        "total_bins": len(results),
        "forecasts": results
    }


# --------------------------------------------------
# COLLECTION POLICY COMPARISON
# --------------------------------------------------

@app.get("/api/policies")
def get_policy_comparison(day: int = Query(default=0, ge=0)):
    all_bins = get_all_bins()

    results = compare_policies(
        all_bins,
        day
    )

    return {
        "message": "Collection policy comparison",
        "day": day,
        "policies": results
    }


# --------------------------------------------------
# ROUTE OPTIMISATION
# --------------------------------------------------

@app.get("/api/routes")
def get_optimized_routes(
    policy: str = Query(default="Threshold"),
    day: int = Query(default=0, ge=0)
):
    if policy not in VALID_POLICIES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid policy. Choose one of: "
                + ", ".join(VALID_POLICIES)
            )
        )

    all_bins = get_all_bins()

    policy_results = compare_policies(
        all_bins,
        day
    )

    selected_ids = policy_results[policy]["selected_bins"]

    selected_data = [
        bin_data
        for bin_data in all_bins
        if bin_data["bin_id"] in selected_ids
    ]

    return optimize_route(selected_data)


# --------------------------------------------------
# MUNICIPAL OFFICER DASHBOARD
# --------------------------------------------------

@app.get("/api/municipal/summary")
def municipal_summary():
    all_bins = get_all_bins()

    return {
        "total_bins": len(all_bins),

        "normal_bins": sum(
            bin_data["status"] == "Normal"
            for bin_data in all_bins
        ),

        "warning_bins": sum(
            bin_data["status"] == "Warning"
            for bin_data in all_bins
        ),

        "critical_bins": sum(
            bin_data["status"] == "Critical"
            for bin_data in all_bins
        ),

        "citizen_reports": len(citizen_reports),

        "reports": citizen_reports
    }


# --------------------------------------------------
# CITIZEN DASHBOARD
# --------------------------------------------------

@app.get("/api/citizen/bins")
def citizen_bins():
    return {
        "available_bins": get_all_bins()
    }


@app.post("/api/citizen/report")
def report_overflow(report: CitizenReport):
    existing_bin = next(
        (
            bin_data
            for bin_data in get_all_bins()
            if bin_data["bin_id"] == report.bin_id
        ),
        None
    )

    if existing_bin is None:
        raise HTTPException(
            status_code=404,
            detail="Bin not found"
        )

    new_report = {
        "bin_id": report.bin_id,
        "area": report.area,
        "description": report.description,
        "status": "Pending"
    }

    citizen_reports.append(new_report)

    return {
        "message": "Overflow report submitted successfully",
        "report": new_report
    }


# --------------------------------------------------
# COLLECTION DRIVER DASHBOARD
# --------------------------------------------------

@app.get("/api/driver/route")
def driver_route():
    all_bins = get_all_bins()

    policy_results = compare_policies(all_bins)

    selected_ids = policy_results["Threshold"]["selected_bins"]

    selected_data = [
        bin_data
        for bin_data in all_bins
        if bin_data["bin_id"] in selected_ids
    ]

    return optimize_route(selected_data)


@app.post("/api/driver/collect/{bin_id}")
def collect_bin(bin_id: str):
    updated_bin = empty_bin(bin_id)

    if updated_bin is None:
        raise HTTPException(
            status_code=404,
            detail="Bin not found"
        )

    return {
        "message": "Bin collected successfully",
        "bin": updated_bin
    }

from io import BytesIO
from PIL import UnidentifiedImageError

@app.post("/api/ai/classify")
async def ai_classify_image(file: UploadFile = File(...)):
    try:
        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="Please upload an image."
            )

        result = classify_waste(BytesIO(contents))
        return result

    except UnidentifiedImageError:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    # --------------------------------------------------
# FRONTEND
# --------------------------------------------------

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR),
    name="frontend"
)
