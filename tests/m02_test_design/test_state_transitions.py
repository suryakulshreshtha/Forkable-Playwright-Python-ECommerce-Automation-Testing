"""Module 02, part 3: state transition testing.

Lesson: course/01-testing-foundations/02-test-design-techniques.md

An order moves through a life cycle. The specification (FR-ORDER-04) is a
state machine:

    confirmed --pack--> packed --ship--> shipped --deliver--> delivered --return--> returned
        |                 |
        +----cancel-------+----> cancelled

State transition testing asks two questions:

1. Does every *valid* transition work?          (6 tests)
2. Is every *other* transition refused?         (24 tests)

The second question is the one people forget, and where the embarrassing
defects live: "customer cancelled an order that had already been delivered".
"""

import itertools

import pytest

from store.domain import (
    ORDER_EVENTS,
    ORDER_TRANSITIONS,
    DomainError,
    OrderStatus,
    can_cancel,
    next_order_status,
)

S = OrderStatus

VALID = [
    (S.CONFIRMED, "pack", S.PACKED),
    (S.PACKED, "ship", S.SHIPPED),
    (S.SHIPPED, "deliver", S.DELIVERED),
    (S.CONFIRMED, "cancel", S.CANCELLED),
    (S.PACKED, "cancel", S.CANCELLED),
    (S.DELIVERED, "return", S.RETURNED),
]


@pytest.mark.parametrize(
    ("state", "event", "expected"), VALID, ids=[f"{s.value}-{e}" for s, e, _ in VALID]
)
def test_valid_transition(state, event, expected):
    assert next_order_status(state, event) is expected


# Every (state, event) pair that is NOT in the table of valid transitions.
# The test data is derived from the test's own VALID list, not from the code
# under test, so a transition wrongly added to the code is still caught.
INVALID = [
    (state, event)
    for state, event in itertools.product(OrderStatus, ORDER_EVENTS)
    if (state, event) not in {(s, e) for s, e, _ in VALID}
]


@pytest.mark.parametrize(("state", "event"), INVALID, ids=[f"{s.value}-{e}" for s, e in INVALID])
def test_invalid_transition_is_refused(state, event):
    with pytest.raises(DomainError) as caught:
        next_order_status(state, event)
    assert caught.value.code == "invalid_transition"


def test_the_code_allows_exactly_the_specified_transitions_and_no_more():
    """A completeness check: the implementation's table equals the specification's."""
    assert {(s, e): target for s, e, target in VALID} == ORDER_TRANSITIONS


def test_the_two_combinations_add_up_to_every_possibility():
    """6 states x 5 events = 30 pairs; 6 valid + 24 invalid. Nothing is untested."""
    assert len(VALID) + len(INVALID) == len(OrderStatus) * len(ORDER_EVENTS) == 30


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (S.CONFIRMED, True),
        (S.PACKED, True),
        (S.SHIPPED, False),
        (S.DELIVERED, False),
        (S.CANCELLED, False),
        (S.RETURNED, False),
    ],
    ids=lambda value: value.value if isinstance(value, OrderStatus) else str(value),
)
def test_only_orders_that_have_not_shipped_can_be_cancelled(state, expected):
    assert can_cancel(state) is expected


def test_a_full_happy_path_through_the_life_cycle():
    """One sequence test: walk the longest path from start to finish."""
    state = S.CONFIRMED
    for event in ("pack", "ship", "deliver", "return"):
        state = next_order_status(state, event)
    assert state is S.RETURNED
