"""
app/main.py - FastAPI entry point
GET /health and POST /analyze-ticket
"""
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.models import TicketRequest, TicketResponse
from app.analyzer import analyze_ticket

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="QueueStorm Investigator", version="1.0.0")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/analyze-ticket")
async def analyze(request: Request):
    # Parse raw body so we can return 400 on bad JSON
    try:
        raw = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "Malformed JSON body."})

    # Validate schema
    try:
        ticket = TicketRequest(**raw)
    except ValidationError as e:
        return JSONResponse(status_code=400, content={"error": f"Missing or invalid fields: {str(e)}"})

    # Reject empty complaint
    if not ticket.complaint or not ticket.complaint.strip():
        return JSONResponse(status_code=422, content={"error": "complaint must not be empty."})

    try:
        result = await analyze_ticket(ticket)
        return JSONResponse(status_code=200, content=result.model_dump())
    except Exception as e:
        logger.error(f"Analysis error for ticket {ticket.ticket_id}: {e}", exc_info=True)
        return JSONResponse(status_code=500, content={"error": "Internal error while processing ticket."})
