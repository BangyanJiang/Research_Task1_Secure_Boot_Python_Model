class ByteAddressableMemory:
    def __init__ (self, size: int):
        self.size = size
        self.data = bytearray(size) # create a bit array with length size

    def read(self, addr: int, nbytes: int) -> bytes:
        self.check(addr, nbytes)
        return bytes(self.data[addr:addr + nbytes])

    def write(self, addr: int, data: bytes) -> None:
        self.check(addr, len(data))
        self.data[addr:addr + len(data)] = data

    def check(self, addr: int, nbytes: int) -> None:
        if addr < 0 or nbytes < 0 or addr + nbytes > self.size: #check if data get out of the array range
            raise IndexError(f"ERR: Out Of Range")

    def reset(self) -> None:
        self.data = bytearray(self.size) #reset memory to all zeros


class ProtectedMemory(ByteAddressableMemory):   #subclassprotect
    def __init__(self, size: int, readlim = None, writelim = None):
        self.size = size
        self.data = bytearray(size)
        self.readlim = readlim or []
        self.writelim = writelim or []

    def overlaps(self, addr: int, nbytes: int, ranges) -> bool:
        for start, end in ranges:
            if addr <= end and addr + nbytes - 1 >= start:  #check if there is a intersection
                return True
        return False

    def read(self, addr: int, nbytes: int) -> bytes:
        if self.overlaps(addr, nbytes, self.readlim):
            raise PermissionError(f"read denied at 0x{addr:X}")
        return super().read(addr, nbytes)   #go back to super

    def write(self, addr: int, data: bytes) -> None:
        if self.overlaps(addr, len(data), self.writelim):
            raise PermissionError(f"write denied at 0x{addr:X}")
        super().write(addr, data)