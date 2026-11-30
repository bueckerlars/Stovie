"""bcrypt password hasher and the bundled common-password list."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

import bcrypt


class BcryptHasher:
    def __init__(self, cost: int = 12) -> None:
        self.cost = cost

    @cached_property
    def dummy_hash(self) -> str:
        return self.hash("dummy-password-for-unknown-accounts")

    def hash(self, password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt(self.cost)).decode()

    def verify(self, password: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode(), hashed.encode())
        except ValueError:  # over 72 bytes or a malformed hash
            return False

    def needs_rehash(self, hashed: str) -> bool:
        try:
            return int(hashed.split("$")[2]) < self.cost
        except (IndexError, ValueError):
            return True


def load_common_passwords() -> frozenset[str]:
    # shortcut: a small list of common passwords of 12+ chars (shorter ones fail the length rule anyway);
    # swap in a top-100k list file when a stronger check is wanted.
    path = Path(__file__).with_name("common_passwords.txt")
    return frozenset(line.strip().lower() for line in path.read_text().splitlines() if line.strip())
