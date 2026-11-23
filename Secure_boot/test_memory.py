import pytest
from Memory import ByteAddressableMemory, ProtectedMemory


# ---------- ByteAddressableMemory ----------

def test_write_then_read():
    m = ByteAddressableMemory(16)
    m.write(4, b"\x11\x22\x33")
    assert m.read(4, 3) == b"\x11\x22\x33"


def test_new_memory_is_all_zero():
    m = ByteAddressableMemory(8)
    assert m.read(0, 8) == bytes(8)


def test_read_out_of_range():
    m = ByteAddressableMemory(16)
    with pytest.raises(IndexError):
        m.read(14, 4)           # 14, 15, 16, 17：后两个越界


def test_write_out_of_range():
    m = ByteAddressableMemory(16)
    with pytest.raises(IndexError):
        m.write(15, b"\x01\x02")


def test_negative_address():
    m = ByteAddressableMemory(16)
    with pytest.raises(IndexError):
        m.read(-1, 1)


def test_last_byte_is_ok():
    m = ByteAddressableMemory(16)
    m.write(15, b"\xAA")
    assert m.read(15, 1) == b"\xAA"


def test_reset_clears():
    m = ByteAddressableMemory(8)
    m.write(0, b"\xFF" * 8)
    m.reset()
    assert m.read(0, 8) == bytes(8)


# ---------- ProtectedMemory ----------

def test_read_inside_range_denied():
    m = ProtectedMemory(32, readlim=[(0x10, 0x13)])
    with pytest.raises(PermissionError):
        m.read(0x10, 4)


def test_read_outside_range_allowed():
    m = ProtectedMemory(32, readlim=[(0x10, 0x13)])
    m.write(0x0C, b"\x01\x02\x03\x04")
    assert m.read(0x0C, 4) == b"\x01\x02\x03\x04"


def test_read_crossing_into_range_denied():
    m = ProtectedMemory(32, readlim=[(0x10, 0x13)])
    with pytest.raises(PermissionError):
        m.read(0x0E, 4)         # 0x0E ~ 0x11，后两个字节在保护区里


def test_write_inside_range_denied():
    m = ProtectedMemory(32, writelim=[(0x10, 0x13)])
    with pytest.raises(PermissionError):
        m.write(0x12, b"\x00")


def test_protected_still_checks_bounds():
    m = ProtectedMemory(16)
    with pytest.raises(IndexError):
        m.read(16, 1)