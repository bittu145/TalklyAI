"""Integration tests for Vobiz telephony provider, webhooks, and dispatch."""
import uuid
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from routes.plivo_routes import build_stream_clear_audio, build_stream_play_audio
from telephony.vobiz_provider import VobizProvider, normalize_e164

A = lambda w: {"Authorization": f"Bearer {w['a']['token']}"}


def test_normalize_e164():
    assert normalize_e164("9876543210") == "+919876543210"
    assert normalize_e164("09876543210") == "+919876543210"
    assert normalize_e164("+91 98765-43210") == "+919876543210"
    assert normalize_e164("+14155550123") == "+14155550123"


def test_stream_protocol_builders():
    plivo_play = build_stream_play_audio("AAAA", stream_id="s1", provider="plivo")
    assert "streamId" not in plivo_play
    assert plivo_play["media"]["payload"] == "AAAA"

    vobiz_play = build_stream_play_audio("AAAA", stream_id="s1", provider="vobiz")
    assert vobiz_play["streamId"] == "s1"
    assert vobiz_play["event"] == "playAudio"
    assert vobiz_play["media"]["contentType"] == "audio/x-mulaw"
    assert vobiz_play["media"]["sampleRate"] == 8000

    assert build_stream_clear_audio(stream_id="s1", provider="plivo") == {"event": "clearAudio"}
    assert build_stream_clear_audio(stream_id="s1", provider="vobiz") == {
        "event": "clearAudio",
        "streamId": "s1",
    }


@pytest.mark.asyncio
async def test_vobiz_provider_rest_calls():
    prov = VobizProvider("MA_TEST123", "tok_secret", default_from="+918065535758")

    ok_resp = MagicMock(status_code=200, text='{"total": 1}')
    ok_resp.json.return_value = {"total": 1}
    with patch("telephony.vobiz_provider.requests.get", return_value=ok_resp) as mock_get:
        res = await prov.verify_credentials()
        assert res["valid"] is True
        _, kwargs = mock_get.call_args
        assert kwargs["headers"]["X-Auth-ID"] == "MA_TEST123"
        assert kwargs["headers"]["X-Auth-Token"] == "tok_secret"

    call_resp = MagicMock(status_code=201, text='{"request_uuid": "vb-req-1"}')
    call_resp.json.return_value = {"request_uuid": "vb-req-1", "message": "Call fired"}
    with patch("telephony.vobiz_provider.requests.post", return_value=call_resp) as mock_post:
        res = await prov.trigger_outbound_call(
            to_phone_number="9876543210",
            lead_id="call-123",
            company_id="comp-1",
            base_url="https://api.talkly.test",
        )
        assert res["provider"] == "vobiz"
        assert res["vobiz_request_uuid"] == "vb-req-1"
        assert res["recipient"] == "+919876543210"
        _, kwargs = mock_post.call_args
        assert kwargs["json"]["answer_url"] == "https://api.talkly.test/api/v1/vobiz/answer?call_id=call-123&company_id=comp-1"
        assert kwargs["json"]["hangup_url"] == "https://api.talkly.test/api/v1/vobiz/hangup?call_id=call-123&company_id=comp-1"

    del_resp = MagicMock(status_code=204, text="")
    with patch("telephony.vobiz_provider.requests.delete", return_value=del_resp) as mock_del:
        assert await prov.hangup_call("vb-uuid-9") is True
        assert mock_del.call_args[0][0].endswith("/Account/MA_TEST123/Call/vb-uuid-9/")


@pytest.mark.asyncio
async def test_connect_vobiz_line_and_settings(client, world, db):
    with patch.object(VobizProvider, "verify_credentials", AsyncMock(return_value={"valid": True})):
        r = await client.post(
            "/api/v1/telephony/connect",
            json={
                "provider": "vobiz",
                "phone_number": "+918069001234",
                "account_sid": "MA_VOBIZ1",
                "auth_token": "vobiz_tok_1",
                "inbound_mode": "ai_agent",
            },
            headers=A(world),
        )
    assert r.status_code == 200
    body = r.json()
    assert body["line"]["provider"] == "vobiz"
    assert body["inbound_webhook_url"].endswith("/api/v1/vobiz/answer")

    settings_r = await client.get("/api/v1/telephony/settings", headers=A(world))
    assert settings_r.status_code == 200
    s_data = settings_r.json()
    assert s_data["connected_line"]["provider"] == "vobiz"
    assert s_data["inbound_webhook_url"].endswith("/api/v1/vobiz/answer")
    assert s_data["inbound_webhook_urls"]["vobiz"].endswith("/api/v1/vobiz/answer")

    phone_doc = await db.phone_numbers.find_one({"phone_number": "+918069001234"})
    assert phone_doc is not None
    assert phone_doc["provider"] == "vobiz"
    assert phone_doc["company_id"] == world["a"]["company_id"]


@pytest.mark.asyncio
async def test_vobiz_answer_xml_and_forward_human(client, world, db):
    cid = world["a"]["company_id"]
    await db.companies.update_one(
        {"company_id": cid},
        {"$set": {
            "telephony": {
                "mode": "custom",
                "provider": "vobiz",
                "phone_number": "+918069009999",
                "account_sid": "MA_VB",
                "auth_token": "tok_vb",
                "inbound_routing": {"mode": "ai_agent", "fallback_number": ""},
            }
        }},
    )
    await db.phone_numbers.insert_one({
        "phone_number": "+918069009999",
        "company_id": cid,
        "provider": "vobiz",
        "status": "active",
    })

    # Outbound answer XML
    call_id = f"vb-out-{uuid.uuid4().hex[:6]}"
    await db.calls.insert_one({
        "call_id": call_id,
        "company_id": cid,
        "customer_name": "Priya",
        "direction": "outbound",
        "provider": "vobiz",
        "status": "Initiated",
        "created_at": datetime.utcnow(),
    })

    with patch("routes.vobiz_routes.prewarm_openai_session", AsyncMock(return_value=None)):
        ans_r = await client.post(
            f"/api/v1/vobiz/answer?call_id={call_id}&company_id={cid}",
            data={"CallUUID": "vb-call-uuid-1", "From": "+918069009999", "To": "+919876543210", "Direction": "outbound"},
        )
    assert ans_r.status_code == 200
    assert "text/xml" in ans_r.headers["content-type"]
    assert '<Stream bidirectional="true" keepCallAlive="true" contentType="audio/x-mulaw;rate=8000">' in ans_r.text
    assert f"/api/v1/vobiz/stream?call_id={call_id}&amp;company_id={cid}" in ans_r.text

    updated_call = await db.calls.find_one({"call_id": call_id})
    assert updated_call["vobiz_call_uuid"] == "vb-call-uuid-1"
    assert updated_call["status"] == "In Progress"

    # Inbound forward_human XML
    await db.companies.update_one(
        {"company_id": cid},
        {"$set": {"telephony.inbound_routing": {"mode": "forward_human", "fallback_number": "+919988776655"}}},
    )
    fwd_r = await client.post(
        "/api/v1/vobiz/answer",
        data={"CallUUID": "vb-in-uuid-2", "From": "+919111222333", "To": "+918069009999", "Direction": "inbound"},
    )
    assert fwd_r.status_code == 200
    assert "<Dial" in fwd_r.text
    assert "<Number>+919988776655</Number>" in fwd_r.text


@pytest.mark.asyncio
async def test_trigger_single_call_via_vobiz(client, world, db):
    cid = world["a"]["company_id"]
    await db.companies.update_one(
        {"company_id": cid},
        {"$set": {
            "plan_type": "trial",
            "conversation_engine": "openai",
            "telephony": {
                "mode": "custom",
                "provider": "vobiz",
                "phone_number": "+918069005555",
                "account_sid": "MA_VB_DISPATCH",
                "auth_token": "tok_vb_dispatch",
                "inbound_routing": {"mode": "ai_agent", "fallback_number": ""},
            },
        }},
    )

    mock_trigger = AsyncMock(return_value={
        "status": "success",
        "provider": "vobiz",
        "call_id": "ignored",
        "vobiz_request_uuid": "vb-dispatch-uuid-1",
        "caller_id": "+918069005555",
        "recipient": "+919876543210",
        "message": "Call fired",
    })

    with patch.object(VobizProvider, "trigger_outbound_call", mock_trigger):
        r = await client.post(
            "/api/v1/calls/trigger",
            json={
                "phone_number": "+919876543210",
                "lead_name": "Aarav",
                "lead_id": world["a"]["lead_id"],
            },
            headers=A(world),
        )

    assert r.status_code == 200, r.text
    res = r.json()
    assert res["provider"] == "vobiz"
    assert res["execution_id"] == "vb-dispatch-uuid-1"
    assert res["caller_id"] == "+918069005555"
    mock_trigger.assert_awaited_once()
