"""Shared value checks for release work items. Callers decide which fields are required."""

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
