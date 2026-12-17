"""Shared strict mailbox/header validation without provider dependencies."""

import re
from email.errors import NonASCIILocalPartDefect
from email.headerregistry import Address
from email.utils import parseaddr

from app.core.exceptions import ValidationError


def validate_header(value: str) -> None:
    if not value or len(value) > 255 or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValidationError("Invalid email header.")


def validate_mailbox(value: str) -> str:
    validate_header(value)
    try:
        try:
            address = Address(addr_spec=value)
        except NonASCIILocalPartDefect:
            display, parsed = parseaddr(value, strict=True)
            if display or parsed != value:
                raise ValueError from None
            local, separator, domain = value.rpartition("@")
            if not separator:
                raise ValueError from None
            address = Address(username=local, domain=domain)
        if (
            not address.username
            or not address.domain
            or address.addr_spec != value
            or not re.fullmatch(r"[A-Za-z0-9.-]+", address.domain.encode("idna").decode("ascii"))
        ):
            raise ValueError
    except Exception:
        raise ValidationError("Invalid email address.") from None
    return value


def normalize_email(value: str) -> str:
    return validate_mailbox(value.strip().lower())
