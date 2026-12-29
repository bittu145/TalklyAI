import asyncio
import logging
import os
import time
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, WebSocket

import mongodb
from auth import require_company_access
from routes.plivo_routes import (
    OPENAI_PREWARM_TASKS,
    PLIVO_CALL_CACHE,
    finalize_plivo_call,
    plivo_realtime_audio_stream,
    prewarm_openai_session,
)
from services.billing_service import billing_service
from telephony.vobiz_provider import VobizProvider, normalize_e164

logger = logging.getLogger("talkly-vobiz-streaming")
vobiz_router = APIRouter()


async def _parse_webhook_payload(request: Request) -> Dict[str, Any]:
    """Parse Vobiz webhook data whether delivered as form-encoded, JSON, or query params."""
    if request.method == "POST":
        content_type = (request.headers.get("content-type") or "").lower()
        if "application/json" in content_type:
            try:
                body = await request.json()
                if isinstance(body, dict):
                    return body
            except Exception:
                pass
        try:
            form_data = await request.form()
            if form_data:
                return dict(form_data)
        except Exception:
            pass
    return dict(request.query_params)


@vobiz_router.api_route("/answer", methods=["GET", "POST"])
async def vobiz_answer_call(
    request: Request,
    call_id: str = Query(None),
    company_id: str = Query(None),
):
    """
    Called by Vobiz when an outbound or inbound call is answered.
    Returns VobizXML directing Vobiz to stream real-time audio over WebSocket
    (or <Dial> to a fallback number when inbound forwarding is configured).
    """
    data = await _parse_webhook_payload(request)

    call_uuid = data.get("CallUUID") or data.get("call_uuid") or data.get("ALegUUID")
    dialed_to = data.get("To") or data.get("to") or ""
    caller_from = data.get("From") or data.get("from") or ""
    direction = data.get("Direction") or data.get("direction") or "outbound"
    logger.info(
        f"Vobiz Call Answered: call_id={call_id}, call_uuid={call_uuid}, "
        f"direction={direction}, from={caller_from}, to={dialed_to}"
    )

    db = mongodb.get_db()
    caller_name = "Inbound Caller"
    lead_match = None

    if not call_id:
        call_id = f"inbound-{int(time.time() * 1000)}"
        clean_to = normalize_e164(str(dialed_to)) or (str(dialed_to) if str(dialed_to).startswith("+") else f"+{dialed_to}")
        clean_from = normalize_e164(str(caller_from)) or (str(caller_from) if str(caller_from).startswith("+") else f"+{caller_from}")

        if not company_id:
            num_doc = await db.phone_numbers.find_one({"phone_number": clean_to, "provider": "vobiz"})
            if not num_doc:
                num_doc = await db.phone_numbers.find_one({"phone_number": clean_to})
            if num_doc and num_doc.get("company_id"):
                company_id = num_doc["company_id"]
            if not company_id:
                comp = await db.companies.find_one({"telephony.phone_number": clean_to})
                if comp and comp.get("company_id"):
                    company_id = comp["company_id"]
            if not company_id:
                logger.warning(f"Vobiz inbound call to unregistered number {clean_to} rejected.")
                unmatched_xml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak>Sorry, this number is not currently in service.</Speak>
    <Hangup/>
</Response>"""
                return Response(content=unmatched_xml.encode("utf-8"), media_type="text/xml; charset=utf-8")

        comp_doc = await db.companies.find_one({"company_id": company_id})
        telephony_cfg = (comp_doc.get("telephony") if comp_doc else None) or {}
        inbound_routing = telephony_cfg.get("inbound_routing") or {}
        if inbound_routing.get("mode") == "forward_human" and inbound_routing.get("fallback_number"):
            fallback_e164 = normalize_e164(inbound_routing["fallback_number"])
            caller_id_e164 = normalize_e164(telephony_cfg.get("phone_number") or clean_to)
            if fallback_e164:
                logger.info(f"Vobiz forwarding inbound call for company {company_id} to {fallback_e164}")
                dial_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Dial callerId="{caller_id_e164}" timeout="30">
        <Number>{fallback_e164}</Number>
    </Dial>
</Response>"""
                return Response(content=dial_xml.encode("utf-8"), media_type="text/xml; charset=utf-8")

        allowance = await billing_service.check_call_allowance(db, company_id)
        if not allowance["allowed"]:
            logger.warning(f"Vobiz inbound call to company {company_id} blocked - {allowance['reason']}")
            busy_xml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Speak>This number is temporarily unable to take calls. Please try again later.</Speak>
    <Hangup/>
</Response>"""
            return Response(content=busy_xml.encode("utf-8"), media_type="text/xml; charset=utf-8")

        digits = "".join(filter(str.isdigit, clean_from))
        if len(digits) >= 10:
            last10 = digits[-10:]
            lead_match = await db.leads.find_one({"phone": {"$regex": last10}, "company_id": company_id})
            if lead_match and lead_match.get("name"):
                caller_name = lead_match["name"].strip()

        comp_ind = (comp_doc.get("industry") if comp_doc else None) or "general_sales"
        await db.calls.insert_one({
            "call_id": call_id,
            "company_id": company_id,
            "customer_id": clean_from,
            "customer_name": caller_name,
            "direction": "inbound",
            "provider": "vobiz",
            "status": "In Progress",
            "vobiz_call_uuid": call_uuid,
            "created_at": datetime.utcnow(),
            "answered_at": datetime.utcnow().isoformat(),
            "industry": comp_ind,
        })
        logger.info(f"Registered Vobiz incoming call: call_id={call_id}, caller={clean_from}, company_id={company_id}")
    else:
        await db.calls.update_one(
            {"call_id": call_id},
            {"$set": {
                "status": "In Progress",
                "provider": "vobiz",
                "vobiz_call_uuid": call_uuid,
                "answered_at": datetime.utcnow().isoformat(),
            }},
        )

    base_url = os.environ.get("BASE_URL", "http://localhost:8000").rstrip("/")
    ws_base = base_url.replace("https://", "wss://").replace("http://", "ws://")

    PLIVO_CALL_CACHE[call_id] = {
        "company_id": company_id,
        "call_id": call_id,
        "call_uuid": call_uuid,
        "provider": "vobiz",
        "direction": direction,
        "customer_name": caller_name if "inbound" in str(call_id) else (lead_match.get("name") if lead_match else None),
    }

    OPENAI_PREWARM_TASKS[call_id] = asyncio.create_task(prewarm_openai_session(call_id, company_id))

    stream_url = f"{ws_base}/api/v1/vobiz/stream?call_id={call_id}&amp;company_id={company_id}"
    xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Stream bidirectional="true" keepCallAlive="true" contentType="audio/x-mulaw;rate=8000">
        {stream_url}
    </Stream>
</Response>"""

    return Response(content=xml_content.encode("utf-8"), media_type="text/xml; charset=utf-8")


@vobiz_router.websocket("/stream")
async def vobiz_realtime_audio_stream(
    websocket: WebSocket,
    call_id: str = Query(None),
    company_id: str = Query(None),
):
    """Bidirectional audio stream endpoint for Vobiz <Stream> WebSocket connections."""
    await plivo_realtime_audio_stream(websocket, call_id=call_id, company_id=company_id, provider="vobiz")


@vobiz_router.api_route("/hangup", methods=["GET", "POST"])
async def vobiz_hangup_handler(
    request: Request,
    call_id: str = Query(None),
    company_id: str = Query(None),
):
    """Called by Vobiz when the call ends."""
    data = await _parse_webhook_payload(request)
    duration = int(data.get("Duration") or data.get("BillDuration") or data.get("duration") or 0)
    hangup_cause = data.get("HangupCause") or data.get("hangup_cause") or "Normal"
    call_uuid = data.get("CallUUID") or data.get("call_uuid")

    if not call_id and call_uuid:
        db = mongodb.get_db()
        match = await db.calls.find_one({"vobiz_call_uuid": call_uuid})
        if match:
            call_id = match.get("call_id")
            company_id = company_id or match.get("company_id")

    logger.info(f"Vobiz Call Ended: call_id={call_id}, duration={duration}s, cause={hangup_cause}")

    await finalize_plivo_call(
        call_id=call_id,
        company_id=company_id,
        duration=duration,
        hangup_cause=hangup_cause,
    )

    return {"status": "success"}


@vobiz_router.get("/numbers")
async def list_vobiz_numbers(
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=100),
    current_user: dict = Depends(require_company_access),
):
    """List phone numbers owned by the company's connected Vobiz account."""
    db = mongodb.get_db()
    company = await db.companies.find_one({"company_id": current_user["company_id"]})
    telephony = (company or {}).get("telephony") or {}
    if telephony.get("provider") != "vobiz":
        raise HTTPException(status_code=400, detail="Vobiz line not connected for this company")

    auth_id = telephony.get("account_sid")
    auth_token = telephony.get("auth_token")
    if not auth_id or not auth_token:
        raise HTTPException(status_code=400, detail="Vobiz credentials missing")

    provider = VobizProvider(auth_id, auth_token)
    numbers = await provider.list_owned_numbers(page=page, per_page=per_page)
    return {"status": "success", "numbers": numbers}
