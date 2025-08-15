from hotglue_models_crm.crm import Contact
from pendulum import parse

from target_virtuous.client import VirtuousSink


class ContactSink(VirtuousSink):
    """Virtuous target sink class."""

    name = "Contacts"
    unified_schema = Contact
    auto_validate_unified_schema = True
    endpoint = "/Contact"
    tags = None

    def get_existing_tags(self) -> list:
        """Get existing tags"""

        if self.tags is not None:
            return self.tags

        # get all tags
        all_tags = {}
        page = 0
        page_size = 100
        while True:
            virtuous_tags = self.request_api(
                "GET", f"/Tag", params={"take": page_size, "skip": page}
            )
            all_tags.update(
                {
                    tag.get("tagName"): tag.get("id")
                    for tag in virtuous_tags.json().get("list", [])
                }
            )
            if not virtuous_tags.json().get("list"):
                break
            page += page_size

        # cache tags
        self.tags = all_tags
        return self.tags

    def get_contact_tags(self, contact_id: str) -> list:
        """Get contact tags"""
        contact_tags = self.request_api("GET", f"/ContactTag/ByContact/{contact_id}")
        return [tag.get("tagId") for tag in contact_tags.json().get("list")]

    def add_tags(self, tags: list, contact_id: str) -> None:
        """Add tags to the contact."""

        if not tags:
            return

        # get existing tags
        existing_tags = self.get_existing_tags()

        # get contact tags
        contact_tags = self.get_contact_tags(contact_id)

        # add tags to contact
        for tag in tags:
            tag_id = existing_tags.get(tag)
            if not tag_id:
                self.logger.warning(f"Tag {tag} not found in Virtuous, skipping")
                continue

            # confirm tag is not already added
            if tag_id in contact_tags:
                self.logger.info(
                    f"Tag {tag} already added to contact {contact_id}, skipping"
                )
                continue

            if tag_id:
                self.request_api(
                    "POST",
                    f"/ContactTag",
                    request_data={
                        "contactId": contact_id,
                        "tagId": existing_tags.get(tag),
                    },
                )
                self.logger.info(f"Tag {tag} added to contact {contact_id}")

    def add_address(self, address: dict, contact_id: str) -> None:
        """Add address to the contact."""
        if not address:
            return

        if address.get("id"):
            method = "PUT"
            endpoint = f"/ContactAddress/{address.get('id')}"
        else:
            method = "POST"
            endpoint = f"/ContactAddress"

        self.request_api(
            method, endpoint, request_data={"contactId": contact_id, **address}
        )
        self.logger.info(f"Address {address.get('id')} added to contact {contact_id}")

    def map_contact_individuals(self, record: dict) -> list:
        """Map contact individuals"""

        # contact individual is required, adding one with the same data from contact and markit as primary
        contact_individual = {
            "prefix": record.get("salutation"),
            "firstName": record.get("first_name"),
            "middleName": record.get("middle_name"),
            "lastName": record.get("last_name"),
        }

        birth_date = record.get("birth_date")
        if birth_date:
            birth_date = parse(birth_date)

            birth_data = {
                "birthMonth": birth_date.month,
                "birthDay": birth_date.day,
                "birthYear": birth_date.year,
                "birthDate": birth_date,
            }
            contact_individual.update(birth_data)

        # add contact methods
        contact_methods = []
        if record.get("email"):
            subscription_status = record.get("subscribe_status", "").lower()
            is_opted_in = subscription_status == "subscribed"
            contact_methods.append(
                {
                    "type": "Home Email",
                    "value": record.get("email"),
                    "isOptedIn": is_opted_in,
                }
            )

        if record.get("phone_numbers"):
            for phone_number in record.get("phone_numbers"):
                contact_methods.append(
                    {
                        "type": phone_number.get("type"),
                        "value": phone_number.get("number"),
                    }
                )

        if contact_methods:
            contact_individual["contactMethods"] = contact_methods

        return contact_individual

    def get_existing_addresses(self, contact_id: str) -> list:
        """Get existing addresses"""
        addresses = self.request_api("GET", f"/ContactAddress/ByContact/{contact_id}")
        return addresses.json()

    def map_addresses(self, addresses: list, contact_id: str) -> list:
        """Map addresses"""

        if not addresses:
            return None

        # get existing addresses
        existing_addresses = None
        if contact_id:
            existing_addresses = self.get_existing_addresses(contact_id)

        # map addresses
        mapped_addresses = []
        for address in addresses:
            address_id = None
            if existing_addresses:
                address_id = next(
                    (
                        add.get("id")
                        for add in existing_addresses
                        if add["label"] == address.get("address_type")
                    ),
                    None,
                )

            mapped_addresses.append(
                {
                    "id": address_id,
                    "address1": address.get("line1"),
                    "address2": address.get("line2"),
                    "city": address.get("city"),
                    "state": address.get("state"),
                    "postal": address.get("postal_code"),
                    "country": address.get("country"),
                    "label": address.get("address_type"),
                }
            )
        return mapped_addresses

    def preprocess_record(self, record: dict, context: dict) -> None:
        """Process the record.

        Args:
            record: Individual record in the stream.
            context: Stream partition or context dictionary.
        """

        # check if contact already exists
        contact_id = None

        # if contact_id is not provided, or wasn't found using externalId, try to find by email
        if not contact_id and record.get("email"):
            contact = self.get_contact_by_email(record.get("email"))
            if contact:
                contact_id = contact.get("id")

        # map contact
        mapped_contact = {
            "id": contact_id,
            "contactType": record.get("type"),
            "name": record.get("name"),
            "description": record.get("description"),
            "website": record.get("website"),
            "tags": record.get("tags"),
        }

        custom_fields = record.get("custom_fields", [])
        if custom_fields:
            mapped_contact["customFields"] = [
                {
                    "name": cf.get("name"),
                    "value": cf.get("value"),
                    "displayName": cf.get("label"),
                }
                for cf in custom_fields
            ]

        # map addresses
        addresses = self.map_addresses(record.get("addresses", []), contact_id)
        mapped_contact["addresses"] = addresses

        # map contact individuals
        mapped_contact["contactIndividuals"] = [self.map_contact_individuals(record)]

        # clean up final payload
        mapped_contact = self.clean_convert(mapped_contact)
        return mapped_contact

    def upsert_record(self, record: str, context: dict):
        tags = record.pop("tags", None)
        addresses = record.pop("addresses", None)

        # create/update contact
        id, success, state_updates = super().upsert_record(record, context)

        # add tags
        self.add_tags(tags, id)

        # add address
        for address in addresses:
            self.add_address(address, id)

        return id, success, state_updates
