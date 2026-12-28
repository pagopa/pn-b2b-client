"""Shared value checks for release work items. Callers decide which fields are required."""

import re

ISSUE_KEY = re.compile(r'[A-Z]+-[0-9]+')
QE_EPIC_KEY = re.compile(r'QA-[0-9]+')

STRATEGIES = {
    'NRT TA STANDARD', 'TA VERTICALE', 'NRT TA AD-HOC', 'NRT TM STANDARD',
    'TM VERTICALE', 'TM ESPLORATIVO', 'NRT TM AD-HOC', 'DESIGN ONLY',
    'TEST DI CARICO', 'TA FE VERTICALE',
}
PRIORITIES = {'Critical', 'High', 'Medium', 'Low'}


def valid_strategies(value):
    return isinstance(value, list) and bool(value) and all(
        isinstance(strategy, str) and strategy in STRATEGIES for strategy in value
    )


def valid_priority(value):
    return isinstance(value, str) and value in PRIORITIES


def branch_has_epic(item):
    """A populated branch requires an Epic. Validate the Epic key separately."""
    return item.get('branch') in (None, '') or bool(item.get('qa_epic'))
