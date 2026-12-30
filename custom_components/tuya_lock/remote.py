"""Open the lock through the official Tuya cloud API."""

import hashlib
import hmac
import json
import time

from aiohttp import ClientError, ClientTimeout

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import CONF_ACCESS_ID, CONF_ACCESS_SECRET


class RemoteError(Exception):
    """Tuya refused or did not answer. Never carries the response, it can have keys."""


class RemoteApi:
    def __init__(self, hass, source, options):
        self._session = async_get_clientsession(hass)
        # The same data center as the Tuya account, on the developer host.
        self._url = source.data["endpoint"].replace("//apigw.", "//openapi.")
        self._id = options[CONF_ACCESS_ID]
        self._secret = options[CONF_ACCESS_SECRET]

    async def _request(self, method, path, token="", body=None):
        data = "" if body is None else json.dumps(body)
        now = str(int(time.time() * 1000))
        digest = hashlib.sha256(data.encode()).hexdigest()
        text = f"{self._id}{token}{now}{method}\n{digest}\n\n{path}"
        headers = {
            "client_id": self._id,
            "sign": hmac.new(self._secret.encode(), text.encode(), hashlib.sha256).hexdigest().upper(),
            "sign_method": "HMAC-SHA256",
            "t": now,
            "Content-Type": "application/json",
        }
        if token:
            headers["access_token"] = token
        try:
            async with self._session.request(
                method, self._url + path, headers=headers, data=data or None,
                timeout=ClientTimeout(total=15),
            ) as response:
                answer = await response.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            raise RemoteError("no answer from Tuya") from err
        if not isinstance(answer, dict) or not answer.get("success"):
            detail = answer if isinstance(answer, dict) else {}
            raise RemoteError(f"{detail.get('code')} {detail.get('msg')}")
        return answer.get("result")

    async def _token(self):
        return (await self._request("GET", "/v1.0/token?grant_type=1"))["access_token"]

    async def async_can_open(self, device_id):
        """Only asks, does not move the lock."""
        types = await self._request(
            "GET", f"/v1.0/devices/{device_id}/door-lock/remote-unlocks", await self._token()
        )
        return any(
            t.get("remote_unlock_type") == "remoteUnlockWithoutPwd" and t.get("open")
            for t in types or ()
        )

    async def async_open(self, device_id):
        """Open once, without retries.

        "open" is always True: a real lock also OPENED when it was sent False to lock it.
        """
        token = await self._token()
        ticket = await self._request("POST", f"/v1.0/devices/{device_id}/door-lock/password-ticket", token)
        if not await self._request(
            "POST", f"/v1.0/smart-lock/devices/{device_id}/password-free/door-operate", token,
            {"ticket_id": ticket["ticket_id"], "open": True},
        ):
            raise RemoteError("the lock did not open")
