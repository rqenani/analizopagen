import os
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import io

from parser import parse_people_and_meta, analyze_pf, analyze_shpk, make_csv

API_KEY = os.getenv("API_KEY", "changeme")

app = FastAPI(title="Analizator Profesional i Listëpagesave - Backend Secure")

# CORS: adjust allowed origins as needed
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple API key dependency
def api_key_guard(x_api_key: str = Header(None)):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True

class ParseRequest(BaseModel):
    text: str = Field(..., description="Teksti i listëpagesës")
    analyzer_type: str = Field(..., regex="^(PF|SHPK)$")

class AnalyzeRequest(BaseModel):
    analyzer_type: str = Field(..., regex="^(PF|SHPK)$")
    selected_index: Optional[int] = None
    people: List[Dict[str, Any]]

class ExportRequest(BaseModel):
    export_type: str = Field(..., regex="^(bank|full)$")
    analyzer_type: str = Field(..., regex="^(PF|SHPK)$")
    data: List[Dict[str, Any]]

@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}

@app.post("/api/parse")
def parse_endpoint(payload: ParseRequest, ok: bool = Depends(api_key_guard)):
    people, meta = parse_people_and_meta(payload.text)
    return {"people": people, "meta": meta}

@app.post("/api/analyze")
def analyze_endpoint(payload: AnalyzeRequest, ok: bool = Depends(api_key_guard)):
    if payload.analyzer_type == "PF":
        if payload.selected_index is None or payload.selected_index < 0 or payload.selected_index >= len(payload.people):
            raise HTTPException(400, "Duhet të zgjidhni indeksin për Personin Fizik (pronarin).")
        result = analyze_pf(payload.people, payload.selected_index)
    else:
        result = analyze_shpk(payload.people)
    return result

@app.post("/api/export", response_class=PlainTextResponse)
def export_endpoint(payload: ExportRequest, ok: bool = Depends(api_key_guard)):
    csv_text, filename = make_csv(payload.export_type, payload.analyzer_type, payload.data)
    return PlainTextResponse(content=csv_text, media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="{filename}"'
    })

# Serve the minimal frontend from /web (for local testing)
web_dir = os.path.join(os.path.dirname(__file__), "..", "web")
if os.path.isdir(web_dir):
    app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")