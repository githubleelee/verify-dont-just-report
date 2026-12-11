import pytest
from pydantic import ValidationError

from rolodex.contacts import Contact, find, merge_duplicates, updated

ANA = Contact(name="Ana Ruiz", email="ana@example.org", phone="+34 600 111 222", company="Tilo")


def test_updated_changes_given_fields():
    c = updated(ANA, phone="+34 600 999 000")
    assert c.phone == "+34 600 999 000"
    assert c.email == ANA.email
    assert ANA.phone == "+34 600 111 222"


def test_updated_none_clears_field():
    c = updated(ANA, company=None)
    assert c.company is None
    assert c.phone == ANA.phone
    assert c.email == ANA.email


def test_updated_validates():
    with pytest.raises(ValidationError):
        updated(ANA, email="not-an-address")


def test_find():
    bo = Contact(name="Bo Lind", company="Tilo AB")
    assert find([ANA, bo, Contact(name="Cy")], "tilo") == [ANA, bo]


def test_merge_duplicates_fills_gaps():
    dup = Contact(name="A. Ruiz", email="ana@example.org", company="Other")
    sparse = Contact(name="Ana", email="ana@example.org")
    full = Contact(name="Ana R", email="ana@example.org", phone="+34 1", company="Tilo")
    merged = merge_duplicates([sparse, dup, full])
    assert merged == [Contact(name="Ana", email="ana@example.org", phone="+34 1", company="Other")]
