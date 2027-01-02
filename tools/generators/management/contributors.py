"""Contributor records from the shared spreadsheet calendar."""

from tools.qe_core.allocation_calendar import AllocationCalendar


def contributors_from_calendar(calendar: AllocationCalendar) -> list[dict[str, str]]:
    """Use the same identity as daily capacity, including people with no allocations."""
    names = {}
    for (identifier, _), day in calendar.daily.items():
        names.setdefault(identifier, day.person)
    return [{'id': identifier, 'name': name} for identifier, name in names.items()]
