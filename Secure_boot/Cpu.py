NUM_REGS = 8
WORD_BYTES = 4


class Cpu:
    def __init__(self, sram):
        self.sram = sram
        self.program = []
        self.rst()
 
    def rst(self) -> None:
        self.reset_n = 0
        self.next_pc = 0
        self.next_halted = 0
        self.next_pending = None
        self.next_wb = 0
        self.next_wb_reg = 0
        self.next_wb_val = 0
        self.pc = 0
        self.regs = [0] * NUM_REGS
        self.halted = 0
        self.pending = None

    def set_reset(self, reset_n: int) -> None:
        self.reset_n = reset_n

    def parse_reg(self, tok: str) -> int:
        if not (tok.startswith("$r") and tok[2:].isdigit()):
            raise ValueError(f"bad register: {tok}")
        n = int(tok[2:])
        if n >= NUM_REGS:
            raise ValueError(f"bad register: {tok}")
        return n

    def parse_addr(self, tok: str) -> int:
        addr = int(tok, 0)
        if addr % WORD_BYTES != 0:
            raise ValueError(f"address not word-aligned: {tok}")
        return addr

    def load_program_text(self, text: str) -> None:
        program = []
        for num, line in enumerate(text.splitlines(), start=1):
            line = line.split(";")[0].strip()
            if line == "":
                continue
            parts = line.split()
            op = parts[0].upper()
            if op in ("READ", "WRITE") and len(parts) == 3:
                program.append((op, self.parse_addr(parts[1]), self.parse_reg(parts[2])))
            elif op in ("NOP", "HALT") and len(parts) == 1:
                program.append((op, 0, 0))
            else:
                raise ValueError(f"illegal instruction at line {num}: {line}")
        self.program = program

    def step(self) -> None:
        self.next_pc = self.pc
        self.next_halted = self.halted
        self.next_pending = None
        self.next_wb = 0

        if self.reset_n == 0:
            return

        regs = list(self.regs)
        if self.pending is not None and self.sram.done == 1:
            regs[self.pending] = self.sram.output
            self.next_wb = 1
            self.next_wb_reg = self.pending
            self.next_wb_val = self.sram.output

        if self.halted == 1:
            return

        if self.pc >= len(self.program):
            self.next_halted = 1
            return

        op, addr, reg = self.program[self.pc]
        if op == "READ":
            self.sram.request_read(addr, "cpu")
            self.next_pending = reg
            self.next_pc = self.pc + 1
        elif op == "WRITE":
            self.sram.request_write(addr, regs[reg], "cpu")
            self.next_pc = self.pc + 1
        elif op == "NOP":
            self.next_pc = self.pc + 1
        elif op == "HALT":
            self.next_halted = 1

    def clock_edge(self) -> None:
        if self.next_wb == 1:
            self.regs[self.next_wb_reg] = self.next_wb_val
        self.pc = self.next_pc
        self.halted = self.next_halted
        self.pending = self.next_pending
        self.next_wb = 0