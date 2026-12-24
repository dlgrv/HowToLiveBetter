"""Persian (fa) gates in verify.py.

A translated chapter must keep Western digits: Persian (۰-۹) and Arabic-Indic
(٠-٩) digits match \\d, so they passed the numbers gate while the site filters and
readers' copy-paste see different characters. Month names replace the Chinese
month digit, so they must fold to it.
"""

import pytest

from translate.steps.verify import verify


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("ژانویه", "1"),
        ("فوریه", "2"),
        ("مارس", "3"),
        ("آوریل", "4"),
        ("مه", "5"),
        ("ژوئن", "6"),
        ("ژوئیه", "7"),
        ("اوت", "8"),
        ("سپتامبر", "9"),
        ("اکتبر", "10"),
        ("نوامبر", "11"),
        ("دسامبر", "12"),
    ],
)
def test_persian_month_folds_to_its_number(name, value):
    assert value in verify.norm_numbers(f"از 30 {name} 2026", lang="fa")


def test_mah_without_a_day_number_is_not_may():
    # «مه» also means fog.
    assert "5" not in verify.norm_numbers("در هوای مه آلود رانندگی نکنید", lang="fa")


@pytest.mark.parametrize("line", ["با ۱۲۰ تماس بگیرید", "با ١٢٠ تماس بگیرید"])
def test_non_western_digits_are_reported(line):
    assert verify.non_western_digit_lines(["سالم 120", line]) == [2]


def test_western_digits_pass():
    assert verify.non_western_digit_lines(["با 120 تماس بگیرید"]) == []
