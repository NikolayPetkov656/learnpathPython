from django import template

from accounts.permissions import can_manage


register = template.Library()


@register.filter
def completion_label(value):
    return "Completed" if value else "To do"


@register.filter
def can_change(obj, user):
    return can_manage(user, obj, "change")


@register.filter
def can_delete(obj, user):
    return can_manage(user, obj, "delete")
