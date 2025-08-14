from target_virtuous.client import VirtuousSink
from hotglue_models_crm.crm import Deal


class DealSink(VirtuousSink):
    """Virtuous target sink class."""

    name = "Deals"
    unified_schema = Deal
    auto_validate_unified_schema = True
    endpoint = "/Gift"

    relation_fields = [{"field": "contact_id", "objectName": "Contacts"}]
    

    def preprocess_record(self, record: dict, context: dict) -> None:
        """Process the record.

        Args:
            record: Individual record in the stream.
            context: Stream partition or context dictionary.
        """

        if not record.get("contact_id") and record.get("contact_email"):
            contact = self.get_contact_by_email(record.get("contact_email"))
            if contact:
                record["contact_id"] = contact.get("id")

        # map deal
        mapped_deal = {
            "contactId": record.get("contact_id"),
            "giftDate": record.get("close_date"),
            "giftType": record.get("type"),
            "amount": record.get("monetary_amount"),
        }

        mapped_deal = self.clean_convert(mapped_deal)
        return mapped_deal