"""Factories that build fresh test data for every test.

Two rules make test data trustworthy:

1. **Every test creates the data it needs.** A test that depends on a shopper
   left behind by another test passes or fails depending on the order tests
   run in. Order changes the moment you run in parallel.
2. **Generated data must be unique and reproducible.** Unique, so that two
   tests never register the same email. Reproducible, so that a failure seen
   in CI can be replayed with the same names and addresses.

Uniqueness comes from a random suffix on each email. Reproducibility comes
from the seed: it is printed at the top of every pytest run, and
``TEST_DATA_SEED=12345 pytest`` replays the same generated values.
"""

from __future__ import annotations

import os
import random
import re
import uuid
from dataclasses import dataclass, replace

from faker import Faker

#: The seed for this run. Set TEST_DATA_SEED to replay a previous run's data.
DATA_SEED: int = int(os.environ.get("TEST_DATA_SEED") or random.SystemRandom().randrange(1, 10**6))

# With pytest-xdist (Module 21) each worker is a separate process that imports this
# module again. Without the next line every worker would pick its OWN random seed, and
# the seed printed at the top of the run would be none of them, so "replay with
# TEST_DATA_SEED=..." would be a lie. The controller process imports this first and
# starts the workers afterwards, so the workers inherit the variable.
os.environ["TEST_DATA_SEED"] = str(DATA_SEED)

_fake = Faker("en_US")
_fake.seed_instance(DATA_SEED)

#: A password that satisfies FR-AUTH-03 (8+ characters, a letter and a digit).
DEFAULT_PASSWORD = "Sup3r-Secret!"

#: country code -> a postcode in that country's usual format
_POSTCODES = {"US": "94107", "GB": "SW1A 1AA", "DE": "10115", "IN": "560001"}


@dataclass(frozen=True)
class Shopper:
    """Someone who can register and sign in."""

    name: str
    email: str
    password: str = DEFAULT_PASSWORD


@dataclass(frozen=True)
class Address:
    """A delivery address, with the field names the checkout form uses."""

    full_name: str
    address_line1: str
    city: str
    postcode: str
    country: str  # ISO code: "US", "GB", "DE" or "IN"

    def as_form(self) -> dict[str, str]:
        return {
            "full_name": self.full_name,
            "address_line1": self.address_line1,
            "city": self.city,
            "postcode": self.postcode,
            "country": self.country,
        }


def new_shopper(**overrides: str) -> Shopper:
    """Build a shopper nobody has registered yet.

    >>> new_shopper(password="short").password
    'short'
    """
    first, last = _fake.first_name(), _fake.last_name()
    # Generated names can contain characters an email address may not
    # (O'Connor, Smith-Jones). Leaving them in would make registration fail
    # for one seed in fifty: a textbook flaky test. So keep letters and digits only.
    local_part = ".".join(re.sub(r"[^a-z0-9]", "", part.lower()) for part in (first, last))
    # .test is a reserved top-level domain: mail to it can never reach a real person.
    email = f"{local_part}.{uuid.uuid4().hex[:8]}@forkmart.test"
    return replace(Shopper(name=f"{first} {last}", email=email), **overrides)


def new_address(country: str = "US", **overrides: str) -> Address:
    """Build a valid delivery address in the given country."""
    address = Address(
        full_name=f"{_fake.first_name()} {_fake.last_name()}",
        address_line1=_fake.street_address(),
        city=_fake.city(),
        postcode=_POSTCODES[country],
        country=country,
    )
    return replace(address, **overrides)
