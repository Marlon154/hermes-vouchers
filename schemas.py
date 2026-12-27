"""What the model sees of each tool."""

from __future__ import annotations

from typing import Any

from .core.codes import CODE_TYPES
from .core.store import KINDS, STATUSES, TRANSACTION_KINDS

_ID = {"type": "integer", "description": "Item id from voucher_list."}

_ITEM = {
    "kind": {"type": "string", "enum": list(KINDS)},
    "name": {"type": "string", "description": "Short title, e.g. '20 % off shoes'."},
    "merchant": {"type": "string", "description": "Shop or brand."},
    "code": {
        "type": "string",
        "description": "Code or card number, exactly as printed. Always a string: leading zeros matter. "
                       "Never read a code from a photo yourself; use voucher_scan_photo.",
    },
    "code_type": {
        "type": "string", "enum": list(CODE_TYPES),
        "description": "Barcode type, as returned by voucher_scan_photo. 'none' if there is no barcode.",
    },
    "pin": {"type": "string"},
    "value": {
        "type": "string",
        "description": "Amount such as '25.00'. For a gift card: the opening balance, only valid when adding.",
    },
    "currency": {"type": "string", "description": "Three letters. Default EUR."},
    "discount": {"type": "string", "description": "Discount in words when it is not an amount, e.g. '20 %'."},
    "expires_on": {"type": "string", "description": "Last valid day, YYYY-MM-DD. Leave it out when there is none."},
    "notes": {"type": "string", "description": "Conditions, minimum order value and the like."},
}


def _tool(name: str, description: str, properties: dict[str, Any], required: tuple[str, ...] = ()) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(required)},
    }


LIST = _tool(
    "voucher_list",
    "List the user's vouchers, coupons, gift cards and loyalty cards, soonest expiry first. Codes are masked.",
    {
        "query": {"type": "string", "description": "Words to find in name, merchant, discount and notes."},
        "kind": {"type": "string", "enum": list(KINDS)},
        "status": {"type": "string", "enum": [*STATUSES, "all"], "description": "Default: active."},
        "expiring_within_days": {"type": "integer", "minimum": 0},
    },
)

GET = _tool(
    "voucher_get",
    "Show one item with its full code, balance, transactions and files. To let the user scan the code at a "
    "checkout, use voucher_show_code instead.",
    {
        "id": _ID,
        "reveal_pin": {"type": "boolean", "description": "Only true when the user asked for the PIN."},
    },
    ("id",),
)

ADD = _tool(
    "voucher_add",
    "Save a new item. Call it without 'confirmed' first: it checks the data and saves nothing. Show the user the "
    "preview, and call it again with confirmed=true only after they agreed.",
    {
        **_ITEM,
        "photo_path": {"type": "string", "description": "Local path of the photo or PDF to keep with the item."},
        "confirmed": {"type": "boolean", "description": "True only after the user approved the preview."},
    },
    ("kind", "name"),
)

UPDATE = _tool(
    "voucher_update",
    "Change an item. Pass only the fields to change; an empty string clears a field. Set status to 'used' or "
    "'archived' to take an item off the list. Items can only be deleted by the user, in the Vouchers page.",
    {
        "id": _ID,
        **_ITEM,
        "status": {"type": "string", "enum": list(STATUSES)},
        "photo_path": {"type": "string", "description": "Local path of a photo or PDF to add to the item."},
    },
    ("id",),
)

TRANSACTION = _tool(
    "voucher_transaction",
    "Record a payment, top-up or correction on a gift card and return the new balance.",
    {
        "id": _ID,
        "type": {"type": "string", "enum": list(TRANSACTION_KINDS)},
        "amount": {
            "type": "string",
            "description": "Positive amount such as '12.50'. Only a correction may be negative.",
        },
        "note": {"type": "string"},
    },
    ("id", "type", "amount"),
)

SCAN = _tool(
    "voucher_scan_photo",
    "Decode the barcodes in a photo with a barcode reader. Saves nothing. With no or several results, ask the user "
    "instead of guessing.",
    {"photo_path": {"type": "string", "description": "Local path of the JPEG, PNG or WebP photo."}},
    ("photo_path",),
)

SHOW = _tool(
    "voucher_show_code",
    "Create a picture of the item's barcode that the user can hold under a scanner. Put the returned MEDIA line in "
    "your reply unchanged to send it.",
    {"id": _ID},
    ("id",),
)
