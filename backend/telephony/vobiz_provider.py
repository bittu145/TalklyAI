import logging
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger("talkly-vobiz-provider")


def normalize_e164(phone_number: str) -> str:
    """Normalize a phone number to E.164 format (+countrycode...)."""
    digits = "".join(filter(str.isdigit, str(phone_number or "")))
    if not digits:
        return ""
    if len(digits) == 10:
        return f"+91{digits}"
    if len(digits) == 11 and digits.startswith("0"):
        return f"+91{digits[1:]}"
    return f"+{digits}"


class VobizProvider:
    """
    Direct Vobiz Telephony Provider for TalklyAI.
    Allows companies to make and receive calls with their own dedicated Vobiz numbers
    using Vobiz's REST API (X-Auth-ID / X-Auth-Token) and VobizXML bidirectional streams.
    """

    BASE_API_URL = "https://api.vobiz.ai/api/v1/Account"

    def __init__(self, auth_id: str, auth_token: str, default_from: Optional[str] = None):
        self.auth_id = (auth_id or "").strip()
        self.auth_token = (auth_token or "").strip()
        self.default_from = default_from

    def is_valid(self) -> bool:
        return bool(self.auth_id and self.auth_token)

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-Auth-ID": self.auth_id,
            "X-Auth-Token": self.auth_token,
        }

    async def verify_credentials(self) -> Dict[str, Any]:
        """Verify the Vobiz Auth ID and Auth Token against Vobiz's Account API."""
        if not self.is_valid():
            return {"valid": False, "error": "Missing Auth ID or Auth Token"}
        last_error = "Invalid credentials"
        endpoints = [
            ("https://api.vobiz.ai/api/v1/auth/me", None),
            (f"{self.BASE_API_URL}/{self.auth_id}/numbers", {"page": 1, "per_page": 1}),
            (f"{self.BASE_API_URL}/{self.auth_id}/balance/INR", None),
            (f"{self.BASE_API_URL}/{self.auth_id}/balance/USD", None),
            (f"{self.BASE_API_URL}/{self.auth_id}/", None),
        ]
        try:
            for url, params in endpoints:
                resp = requests.get(
                    url,
                    headers=self._headers(),
                    params=params,
                    timeout=10,
                )
                if resp.status_code == 200:
                    data = resp.json() if resp.text else {}
                    return {
                        "valid": True,
                        "account_id": self.auth_id,
                        "numbers_total": data.get("total") or data.get("meta", {}).get("total_count"),
                    }
                if resp.status_code in (401, 403):
                    msg = resp.text
                    try:
                        err_json = resp.json()
                        msg = (err_json.get("error") or {}).get("message") or err_json.get("message") or msg
                    except Exception:
                        pass
                    return {"valid": False, "error": f"Vobiz error {resp.status_code}: {msg}"}
                last_error = f"Vobiz error {resp.status_code}: {resp.text}"
            return {"valid": False, "error": last_error}
        except Exception as e:
            logger.error(f"Failed to verify Vobiz credentials: {e}")
            return {"valid": False, "error": str(e)}

    async def list_owned_numbers(self, page: int = 1, per_page: int = 25) -> List[Dict[str, Any]]:
        """List phone numbers owned by this Vobiz account."""
        url = f"{self.BASE_API_URL}/{self.auth_id}/numbers"
        try:
            resp = requests.get(
                url,
                headers=self._headers(),
                params={"page": page, "per_page": per_page},
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json() if resp.text else {}
                if isinstance(data, list):
                    return data
                return data.get("objects") or data.get("numbers") or data.get("data") or []
            return []
        except Exception as e:
            logger.error(f"Failed to list Vobiz numbers: {e}")
            return []

    async def trigger_outbound_call(
        self,
        to_phone_number: str,
        lead_id: str,
        company_id: str,
        from_phone_number: Optional[str] = None,
        base_url: str = "",
        extra_user_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Trigger an outbound call using Vobiz REST API.
        The caller ID is strictly the company's Vobiz number.
        """
        caller_id = (from_phone_number or self.default_from or "").replace(" ", "").replace("-", "")
        if not caller_id:
            raise ValueError("No caller phone number configured for Vobiz outbound call")

        caller_e164 = normalize_e164(caller_id)
        to_e164 = normalize_e164(to_phone_number)
        if not to_e164:
            raise ValueError("Invalid recipient phone number for Vobiz outbound call")

        clean_base = (base_url or "").rstrip("/")
        url = f"{self.BASE_API_URL}/{self.auth_id}/Call/"
        answer_url = f"{clean_base}/api/v1/vobiz/answer?call_id={lead_id}&company_id={company_id}"
        hangup_url = f"{clean_base}/api/v1/vobiz/hangup?call_id={lead_id}&company_id={company_id}"

        payload = {
            "from": caller_e164,
            "to": to_e164,
            "answer_url": answer_url,
            "answer_method": "POST",
            "hangup_url": hangup_url,
            "hangup_method": "POST",
        }

        logger.info(f"Originating Vobiz call from {caller_e164} to {to_e164} via answer_url: {answer_url}")

        resp = requests.post(url, headers=self._headers(), json=payload, timeout=15)
        if resp.status_code in (200, 201, 202):
            call_data = resp.json() if resp.text else {}
            req_uuid = call_data.get("request_uuid") or call_data.get("call_uuid") or call_data.get("api_id")
            return {
                "status": "success",
                "provider": "vobiz",
                "call_id": lead_id,
                "vobiz_request_uuid": req_uuid,
                "caller_id": caller_e164,
                "recipient": to_e164,
                "message": call_data.get("message", "Call initiated successfully"),
            }

        logger.error(f"Vobiz outbound call failed: {resp.status_code} - {resp.text}")
        raise RuntimeError(f"Vobiz Error ({resp.status_code}): {resp.text}")

    async def hangup_call(self, call_uuid: str) -> bool:
        """Terminate an active call using Vobiz REST API."""
        if not call_uuid:
            return False
        url = f"{self.BASE_API_URL}/{self.auth_id}/Call/{call_uuid}/"
        try:
            logger.info(f"Hanging up Vobiz call {call_uuid} via REST API")
            resp = requests.delete(url, headers=self._headers(), timeout=10)
            if resp.status_code in (200, 202, 204):
                logger.info(f"Vobiz call {call_uuid} successfully terminated.")
                return True
            logger.warning(f"Vobiz hangup status: {resp.status_code} - {resp.text}")
            return False
        except Exception as e:
            logger.error(f"Error hanging up Vobiz call {call_uuid}: {e}")
            return False
