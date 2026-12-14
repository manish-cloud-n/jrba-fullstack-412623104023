from pricing import is_peak, check_slot, quote


def test_peak_hour():
    assert is_peak(18) is True


def test_closing_hour():
    assert check_slot(21, 1) is None


def test_gst_rounding():
    result = quote(375, "2026-12-14", 10, 1)
    assert result["gst"] == 68