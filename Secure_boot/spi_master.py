reg_addr = 0x0  #read addr
reg_cmd = 0x4   #1(cmd_read):start read
reg_flag = 0x8  #status
reg_data = 0xC  #read data output
cmd_read = 1    

class Master:
    def __init__(self, flash):
        self.flash = flash
        self.rst()

    def rst(self) -> None:
        # input
        self.next_addr = 0      #bootrom write addr
        self.next_start = 0     #bootrom write legal cmd
        self.next_error = 0     #bootrom write ilegal cmd
        self.next_capture = 0   #flash data done
        self.next_data = 0
        # register
        self.addr = 0
        self.wait = 0           #waiting flash data
        self.done = 0           #data is rdy
        self.error = 0
        self.data = 0           #data

    #bootrom writing
    def apply_register_write(self, reg: int, value: int) -> None:
        if reg == reg_addr:
            self.next_addr = value
        elif reg == reg_cmd:
            if value == cmd_read and self.wait == 0 and self.next_start == 0:   #is value a cmd? AND is master free? AND is this first cmd in this clk cycle?
                self.next_start = 1
                self.flash.request_read(self.next_addr)
            else:
                self.next_error = 1

    def read_register(self, reg: int) -> int:
        if reg == reg_addr:
            return self.addr
        if reg == reg_flag:
            busy = self.wait or self.next_start #busy while waiting for data or get a cmd
            return busy + self.done * 2 + self.error * 4
        if reg == reg_data:
            return self.data
        return 0
    
    #combinational logic
    def step(self) -> None:
        if self.wait == 1 and self.flash.done == 1:
            self.next_capture = 1
            self.next_data = self.flash.output

    #sequential logic
    def clock_edge(self) -> None:
        self.addr = self.next_addr
        if self.next_start == 1:
            self.wait = 1
            self.done = 0
        if self.next_capture == 1:
            self.data = self.next_data
            self.wait = 0
            self.done = 1
        if self.next_error == 1:
            self.error = 1
        self.next_start = 0
        self.next_capture = 0
        self.next_error = 0