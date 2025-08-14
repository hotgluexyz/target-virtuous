"""Virtuous target sink class, which handles writing streams."""

from __future__ import annotations

from target_hotglue.client import HotglueSink
from datetime import datetime


class VirtuousSink(HotglueSink):
    """Virtuous target sink class."""

    base_url = "https://api.virtuoussoftware.com/api"

    @property
    def http_headers(self) -> dict:
        """Return the http headers needed."""
        headers = {
            "Authorization": f"Bearer {self.config.get('api_key')}"
        }
        return headers

    def upsert_record(self, record: dict, context: dict):
        state_updates = dict()
        id = record.pop("id", None)
        http_method = "POST"
        endpoint = self.endpoint
        action = "created"
        if id:
            http_method = "PUT"
            endpoint = f"{self.endpoint}/{id}"
            action = "updated"
            state_updates = {"is_updated": True}
        
        response = self.request_api(
            http_method, endpoint=endpoint, request_data=record
        )
        id = response.json().get("id")
        self.logger.info(f"{self.name} {action} with id: {id}")
        return id, True, state_updates
    
    def clean_convert(self, input):
        """Cleans all None values from a list or dict."""
        if isinstance(input, list):
            return [self.clean_convert(i) for i in input]
        elif isinstance(input, dict):
            output = {}
            for k, v in input.items():
                v = self.clean_convert(v)
                if isinstance(v, list):
                    output[k] = [i for i in v if i is not None]
                elif v is not None:
                    output[k] = v
            return output
        elif isinstance(input, datetime):
            return input.isoformat()
        elif input is not None:
            return input
    
    def get_contact_by_email(self, email: dict) -> dict:
        """Get existing contact"""
        contact = None
        
        try:
            contact = self.request_api(
                "GET",
                f"/Contact/Find",
                params={"email": email}
            )
            contact = contact.json()
        except:
            self.logger.warning(f"Couldn't find contact by email '{email}'")

        return contact