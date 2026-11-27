from datetime import date

from src.depreciation import book_value, months_elapsed


def test_months_elapsed_counts_whole_months():
    assert months_elapsed(date(2024, 1, 15), date(2024, 7, 15)) == 6
    assert months_elapsed(date(2024, 1, 15), date(2024, 7, 14)) == 5


def test_book_value_half_life():
    # 1,200 over 5 years, 30 months later -> half depreciated
    assert book_value(1200.0, date(2020, 1, 1), 5, date(2022, 7, 1)) == 600.0


def test_book_value_future_acquisition_equals_cost():
    assert book_value(1000.0, date(2027, 1, 1), 5, date(2026, 11, 27)) == 1000.0


def test_book_value_same_day_equals_cost():
    assert book_value(1000.0, date(2026, 11, 27), 5, date(2026, 11, 27)) == 1000.0


def test_book_value_fully_depreciated_is_zero():
    assert book_value(5000.0, date(2010, 1, 1), 5, date(2026, 11, 27)) == 0.0
