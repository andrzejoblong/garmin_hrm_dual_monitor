"""Tests for the heart rate reader module."""

import pytest

from garmin_hrm_dual_monitor.reader import parse_heart_rate


def test_parse_heart_rate_uint8_format():
    """Test parsing heart rate in UINT8 format."""
    # Format flag = 0 (UINT8), sensor contact detected (bits 1-2 = 11), HR = 75
    data = bytearray([0x06, 0x4B])  # 0x06 = 0b00000110 (contact detected)
    hr, contact, debug_info = parse_heart_rate(data, debug=True)
    assert hr == 75
    assert contact is True


def test_parse_heart_rate_uint16_format():
    """Test parsing heart rate in UINT16 format."""
    # Format flag = 1 (UINT16), sensor contact detected, HR = 300 (0x012C)
    data = bytearray([0x07, 0x2C, 0x01])  # 0x07 = 0b00000111
    hr, contact, debug_info = parse_heart_rate(data)
    assert hr == 300
    assert contact is True


def test_parse_heart_rate_low_value():
    """Test parsing low heart rate value."""
    data = bytearray([0x06, 0x28])  # 40 bpm with contact
    hr, contact, debug_info = parse_heart_rate(data)
    assert hr == 40
    assert contact is True


def test_parse_heart_rate_high_value():
    """Test parsing high heart rate value."""
    data = bytearray([0x06, 0xC8])  # 200 bpm with contact
    hr, contact, debug_info = parse_heart_rate(data)
    assert hr == 200
    assert contact is True


def test_parse_heart_rate_no_contact():
    """Test parsing heart rate when sensor is not in contact."""
    # Sensor contact not detected (bits 1-2 = 10)
    data = bytearray([0x04, 0x48])  # 0x04 = 0b00000100 (no contact)
    hr, contact, debug_info = parse_heart_rate(data)
    assert hr == 72
    assert contact is False


def test_parse_heart_rate_contact_not_supported():
    """Test parsing heart rate when contact detection is not supported (Garmin HRM-Dual)."""
    # Contact detection not supported (bits 1-2 = 00)
    data = bytearray([0x00, 0x4D])  # 0x00 = 0b00000000 (feature not supported)
    hr, contact, debug_info = parse_heart_rate(data, debug=True)
    assert hr == 77
    assert contact is True  # Assume contact when feature not supported
    assert debug_info["contact_supported"] is False


def test_parse_heart_rate_with_rr_intervals():
    """Test parsing heart rate with RR-Interval data (Garmin HRM-Dual)."""
    # Flag 0x10 = 0b00010000 (RR-Interval present)
    # HR = 70 (0x46), RR intervals: 0x0609
    data = bytearray([0x10, 0x46, 0x09, 0x06])
    hr, contact, debug_info = parse_heart_rate(data, debug=True)
    assert hr == 70
    assert contact is True
    assert debug_info["rr_interval_present"] == 1
    assert len(debug_info["rr_intervals"]) == 1
    # RR value 0x0609 = 1545 in decimal, converted: (1545/1024)*1000 ≈ 1509ms
    assert 1500 < debug_info["rr_intervals"][0] < 1520


def test_parse_heart_rate_with_multiple_rr_intervals():
    """Test parsing heart rate with multiple RR-Interval values."""
    # Flag 0x10, HR = 70 (0x46), Multiple RR intervals
    data = bytearray([0x10, 0x46, 0x17, 0xD4, 0xC0, 0x01])
    hr, contact, debug_info = parse_heart_rate(data, debug=True)
    assert hr == 70
    assert contact is True
    assert debug_info["rr_interval_present"] == 1
    assert len(debug_info["rr_intervals"]) == 2  # Two RR intervals
