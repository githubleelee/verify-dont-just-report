"""Contacts and edits to them.

Contacts are immutable pydantic models; edits return new contacts and are
validated like the original (an e-mail address must contain ``@``, a phone
number only digits, spaces and a leading ``+``).
"""
import re

from pydantic import BaseModel, ConfigDict, field_validator

_PHONE = re.compile(r"\+?[0-9 ]{3,20}")


class Contact(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    email: str | None = None
    phone: str | None = None
    company: str | None = None

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be blank")
        return value

    @field_validator("email")
    @classmethod
    def _email_shape(cls, value: str | None) -> str | None:
        if value is not None and "@" not in value:
            raise ValueError("not an e-mail address")
        return value

    @field_validator("phone")
    @classmethod
    def _phone_shape(cls, value: str | None) -> str | None:
        if value is not None and not _PHONE.fullmatch(value):
            raise ValueError("not a phone number")
        return value


def updated(contact: Contact, *, name=None, email=None, phone=None, company=None) -> Contact:
    """A copy of ``contact`` with the given fields changed.

    Fields that are not passed keep their value; passing ``None`` for
    ``email``, ``phone`` or ``company`` clears it.
    """
    changes = {"name": name, "email": email, "phone": phone, "company": company}
    data = contact.model_dump()
    data.update({field: value for field, value in changes.items() if value is not None})
    return Contact.model_validate(data)


def find(contacts: list[Contact], text: str) -> list[Contact]:
    """Contacts whose name, e-mail or company contains ``text`` (case-insensitive)."""
    needle = text.casefold()
    hits = []
    for c in contacts:
        fields = (c.name, c.email or "", c.company or "")
        if any(needle in f.casefold() for f in fields):
            hits.append(c)
    return hits


def merge_duplicates(contacts: list[Contact]) -> list[Contact]:
    """Merge contacts with the same e-mail address, keeping the first one's
    values and filling its empty fields from the later ones."""
    by_email: dict[str, Contact] = {}
    merged: list[Contact] = []
    for c in contacts:
        if c.email is None or c.email not in by_email:
            merged.append(c)
            if c.email is not None:
                by_email[c.email] = c
            continue
        first = by_email[c.email]
        fill = {k: v for k, v in c.model_dump().items() if getattr(first, k) is None and v is not None}
        new = first.model_copy(update=fill)
        merged[merged.index(first)] = new
        by_email[c.email] = new
    return merged
