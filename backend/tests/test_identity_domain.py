import pytest

from stovie.modules.identity.domain.model import PasswordPolicy, hash_token, new_token, normalize_email
from stovie.platform.kernel.errors import ValidationFailed

policy = PasswordPolicy(frozenset({"password1234"}))


def test_password_policy():
    policy.check("correct horse battery")
    policy.check("ü" * 36)  # 72 bytes exactly
    for bad, code in [
        ("short", "password_too_short"),
        ("Password1234", "password_common"),
        ("ü" * 37, "password_too_long"),  # 74 bytes, 37 chars
        ("a" * 73, "password_too_long"),
    ]:
        with pytest.raises(ValidationFailed) as e:
            policy.check(bad)
        assert e.value.code == code


def test_too_long_message_is_clear_german():
    with pytest.raises(ValidationFailed) as e:
        policy.check("a" * 80)
    assert "72 Byte" in e.value.detail


def test_tokens():
    t = new_token()
    assert len(t) >= 43 and t != new_token()
    assert hash_token(t) != t and len(hash_token(t)) == 64


def test_email():
    assert normalize_email("  Foo@Example.COM ") == "foo@example.com"
    assert normalize_email("a.b+c_d-e@sub.my-host.de") == "a.b+c_d-e@sub.my-host.de"
    rejected = ["nope", "a@b", "a b@c.de", "x" * 250 + "@a.de", "müller@a.de", "a@müller.de", "o'b@a.de"]
    for bad in [*rejected, ".a@b.de", "a..b@c.de", "a@-b.de", "a@b.d1", "\u212a@a.de"]:
        with pytest.raises(ValidationFailed):
            normalize_email(bad)
