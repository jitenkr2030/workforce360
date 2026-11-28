"""Custom template tags for WorkForce 360."""
from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Get a value from a dict by key."""
    if dictionary is None:
        return None
    return dictionary.get(key)


@register.filter
def get_attr(obj, attr):
    """Get an attribute (dotted) from an object."""
    if obj is None:
        return None
    for part in attr.split("."):
        if obj is None:
            return None
        obj = getattr(obj, part, None)
    return obj


@register.filter
def currency(amount):
    """Format as Indian Rupees."""
    if amount is None:
        return "—"
    try:
        return f"₹{float(amount):,.2f}"
    except (TypeError, ValueError):
        return str(amount)


@register.simple_tag
def status_class(status):
    """Map a status string to a CSS class."""
    mapping = {
        "approved": "approved", "active": "active", "paid": "approved",
        "pending": "pending", "submitted": "pending", "draft": "draft",
        "rejected": "rejected", "cancelled": "rejected", "inactive": "inactive",
        "present": "present", "absent": "absent", "late": "late", "leave": "leave",
    }
    return mapping.get(str(status).lower(), "pending")
