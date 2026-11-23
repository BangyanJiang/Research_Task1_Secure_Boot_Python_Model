from Memory import ByteAddressableMemory

WORD_BYTES = 4


class Sram(ByteAddressableMemory):
    def __init__(self, size: int, start: int, end: int):
        super().__init__(size)
        self.start = start
        self.end = end
        self.rst()

    def rst(self) -> None:
        self.reset()            # reset：SRAM
        self.rom_flag = 1       #1:bootrom 0:cpu
        self.verified = 0       
        #input
        self.next_flag = 0      #request?
        self.next_write = 0
        self.next_addr = 0
        self.next_data = 0
        self.next_who = ""      #bootrom request or cpu
        #output
        self.done = 0
        self.output = 0
        self.denied = 0

    #top
    def set_boot_state(self, rom_flag: int, verified: int) -> None:
        self.rom_flag = rom_flag
        self.verified = verified

    #bootrom & cpu
    def request_read(self, addr: int, who: str) -> None:
        self.next_flag = 1
        self.next_write = 0
        self.next_addr = addr
        self.next_who = who

    def request_write(self, addr: int, data: int, who: str) -> None:
        self.next_flag = 1
        self.next_write = 1
        self.next_addr = addr
        self.next_data = data
        self.next_who = who

    def protect_checker(self, addr: int) -> bool:
        last = addr + WORD_BYTES - 1
        return addr <= self.end and last >= self.start

    def locker(self, addr: int, who: str) -> bool:
        if not self.protect_checker(addr):
            return True
        if self.rom_flag == 1:
            return who == "bootrom"
        return self.verified == 1

    #combinational logic
    def step(self) -> None:
        pass

    #sequential logic
    def clock_edge(self) -> None:
        self.done = 0
        self.denied = 0
        if self.next_flag == 1: #any request?
            if not self.locker(self.next_addr, self.next_who):  #denied by locker?
                self.denied = 1
                if self.next_write == 0:    #read?
                    self.output = 0         #fake data
                    self.done = 1           #still telling cpu reading is done
            elif self.next_write == 1:
                raw = self.next_data.to_bytes(WORD_BYTES, "little")
                self.write(self.next_addr, raw)
            else:
                raw = self.read(self.next_addr, WORD_BYTES)
                self.output = int.from_bytes(raw, "little")
                self.done = 1
        self.next_flag = 0