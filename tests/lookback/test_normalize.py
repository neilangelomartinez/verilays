"""Light normalisation: values that mean the same compare equal, and values that don't stay apart."""
import uuid
from datetime import date

from verilays.lookback.normalize import LEADING_ZERO_LOST, same


def test_a_leading_zero_is_kept_as_text_but_matches_a_number_that_lost_it_with_a_note():
    # A spreadsheet stores 0501234567 as the number 501234567: still the same phone, and the report says how.
    assert same("0501234567", 501234567) == (True, LEADING_ZERO_LOST)
    assert same("0501234567", "0501234568")[0] is False


def test_database_types_compare_by_their_text():
    booking = uuid.UUID("3f2b6a1e-2c4d-4e5f-8a9b-0c1d2e3f4a5b")
    assert same(str(booking), booking)[0] is True
    assert same("2026-11-03", date(2026, 11, 3))[0] is True
    assert same("2026-11-04", date(2026, 11, 3))[0] is False


def test_a_leading_zero_is_still_kept_when_both_sides_have_it():
    assert same(" 0501234567", "0501234567")[0] is True


def test_zero_and_decimals_below_one_are_still_numbers():
    assert same("0", 0)[0] is True
    assert same("0.5", 0.5)[0] is True
    assert same("4", 4.0)[0] is True


def test_a_flag_written_as_text_equals_the_real_boolean():
    # A records export says TRUE, a JSON table says true, the setup's expected value is typed as text.
    assert same("true", True)[0] is True
    assert same("TRUE", True)[0] is True
    assert same(" False ", False)[0] is True
    assert same("true", False)[0] is False
    assert same("true", "yes")[0] is False  # only true and false are flags: "yes" stays text


def test_an_expected_true_on_a_real_boolean_record_is_not_a_false_mismatch():
    from verilays import lookback
    from verilays.lookback.types import Action

    setup = lookback.read_setup(
        "tools:\n  confirm_booking:\n    lookup_field:\n      id: booking_id\n"
        "    fields_to_compare:\n      day: day\n    expected:\n      paid: \"true\"\n")
    action = Action(call_id="c1", time="2026-12-04T10:00:00Z", agent="a", tool="confirm_booking",
                    arguments={"day": "2026-12-09"}, result={"booking_id": "b1"})

    paid = lookback.run_lookback([action], [{"id": "b1", "day": "2026-12-09", "paid": True}], setup)
    unpaid = lookback.run_lookback([action], [{"id": "b1", "day": "2026-12-09", "paid": False}], setup)

    assert paid[0].status == "verified"
    assert unpaid[0].status == "mismatch" and unpaid[0].diff[0].column == "paid"


def test_one_phone_number_written_two_ways_is_equal():
    # The agent sent E.164; ServiceTitan's export formats it for people.
    assert same("+15551234567", "(555) 123-4567")[0] is True
    assert same("555-123-4567", 5551234567)[0] is True
    assert same("+1 555 123 4567", "15551234567")[0] is True
    assert same("+15551234567", "(555) 123-4568")[0] is False
    assert same("2026-12-08", "20261208")[0] is False  # a date isn't a phone number


def test_a_us_date_from_an_export_equals_the_same_iso_date():
    # ServiceTitan's CSV writes month first and a 12-hour clock; the agent sent ISO.
    assert same("2026-12-08T11:00:00", "12/8/2026 11:00 AM")[0] is True
    assert same("2026-12-08T23:30:00", "12/08/2026 11:30 pm")[0] is True
    assert same("2026-12-08T14:05:00", "12/8/2026 14:05")[0] is True
    assert same("2026-12-08", "12/8/2026")[0] is True
    assert same("2026-08-12", "12/8/2026")[0] is False  # month first, never day first
