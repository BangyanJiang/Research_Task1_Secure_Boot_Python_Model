from Memory import ByteAddressableMemory

WORD_BYTES = 4

#read only volatile memory
class Flash(ByteAddressableMemory):
    def __init__(self, size: int):
        super().__init__(size)
        self.rst()

    def rst(self) -> None:
        # input
        self.next_flag = 0  #1 stands for reading request 
        self.next_addr = 0  #reading addr
        # output
        self.done = 0       #output is renewed
        self.output = 0     #read output

    #firmware image
    def load_image(self, data: bytes) -> None:
        self.write(0, data) #no need to write self.reg.write

    def request_read(self, addr: int) -> None:
        self.next_flag = 1
        self.next_addr = addr

    #combinational logic
    def step(self) -> None:
            pass

    #sequential logic
    def clock_edge(self) -> None:
        if self.next_flag == 1:
            raw = self.read(self.next_addr, WORD_BYTES)
            self.output = int.from_bytes(raw, "little")
            self.done = 1
        else:
            self.done = 0
        self.next_flag = 0