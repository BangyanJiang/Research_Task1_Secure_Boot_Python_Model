import pytest
from Memory import ByteAddressableMemory, ProtectedMemory


def test_write_then_read(): #testcase1
    mem = ByteAddressableMemory(16)
    mem.write(4, bytes([1, 2, 3]))
    assert mem.read(4, 3) == bytes([1, 2, 3])   #check write and read


def test_out_of_range():    #testcase2
    mem = ByteAddressableMemory(16)
    with pytest.raises(IndexError):
        mem.read(15, 2)                         #check indexerr


def test_reset_clears_memory(): #testcase3
    mem = ByteAddressableMemory(16)
    mem.write(0, bytes([1]))
    mem.reset()
    assert mem.read(0, 1) == bytes([0])            #check rst       


def test_protected_read_denied():   #testcase4
    mem = ProtectedMemory(0x400, readlim = [(0x100, 0x10F)])
    with pytest.raises(PermissionError):
        mem.read(0x0FE, 4)                          #check protect memo half inside half outside


def test_unprotected_read_allowed():    #testcase5
    mem = ProtectedMemory(0x400, readlim = [(0x100, 0x10F)])
    mem.write(0x200, b"\xAB")
    assert mem.read(0x200, 1) == b"\xAB"            #check outside the protect section