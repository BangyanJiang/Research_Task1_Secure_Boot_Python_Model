from spi_flash import Flash
from spi_master import Master
from sram import Sram
from AsconVerifier import AsconVerifier
from BootRomController import (BootRomController, MAN_ISSUE, MAN_WAIT, CHECK, COPY_ISSUE,
                               COPY_WAIT, VERIFY, VERIFY_WAIT, PASS, FAIL)
from Cpu import Cpu

FLASH_SIZE = 0x1000
SRAM_SIZE = 0x1000
SECRET_START = 0x100
SECRET_END = 0x10F
SECRET_VALUE = 0xC0DEF00D
PAYLOAD_BASE = 0x400
DEVICE_KEY = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
TAG_POS = 24
QUIET_STATES = (MAN_ISSUE, MAN_WAIT, COPY_ISSUE, COPY_WAIT)

STATE_NAMES = {MAN_ISSUE: "MAN_ISSUE", MAN_WAIT: "MAN_WAIT", CHECK: "CHECK",
               COPY_ISSUE: "COPY_ISSUE", COPY_WAIT: "COPY_WAIT", VERIFY: "VERIFY",
               VERIFY_WAIT: "VERIFY_WAIT", PASS: "PASS", FAIL: "FAIL"}


class Top:
    def __init__(self, image_path: str, secret_addr: int = SECRET_START, bad_tag: bool = False):
        with open(image_path, "rb") as f:
            image = bytearray(f.read())
        if bad_tag:
            image[TAG_POS] ^= 0x01
        self.image = bytes(image)
        self.secret_addr = secret_addr

        self.flash = Flash(FLASH_SIZE)
        self.master = Master(self.flash)
        self.sram = Sram(SRAM_SIZE, SECRET_START, SECRET_END)
        self.verifier = AsconVerifier(self.sram, DEVICE_KEY)
        self.bootrom = BootRomController(self.master, self.sram, self.verifier,
                                         FLASH_SIZE, PAYLOAD_BASE, SRAM_SIZE - PAYLOAD_BASE)
        self.cpu = Cpu(self.sram)
        self.modules = [self.bootrom, self.master, self.flash, self.sram, self.verifier, self.cpu]
        self.reset()

    def reset(self) -> None:
        for m in self.modules:
            m.rst()
        self.flash.load_image(self.image)
        self.sram.write(self.secret_addr, SECRET_VALUE.to_bytes(4, "little"))
        self.cpu_loaded = False
        self.cycle = 0
        self.trace = []
        self.log("reset, BootROM starts reading the manifest")

    def log(self, msg: str) -> None:
        self.trace.append(f"[cycle {self.cycle:4d}] {msg}")

    def tick(self) -> None:
        b, cpu, sram = self.bootrom, self.cpu, self.sram

        sram.set_boot_state(b.cpu_reset, b.post_boot_verified)
        cpu.set_reset(1 - b.cpu_reset)
        if b.cpu_reset == 0 and not self.cpu_loaded:
            text = sram.read(b.entry_pc, b.payload_size()).decode("ascii")
            cpu.load_program_text(text)
            self.cpu_loaded = True
            self.log(f"CPU released, program loaded from SRAM 0x{b.entry_pc:04X}")

        old_state = b.state
        old_halted = cpu.halted
        old_irq = b.unsecure_interrupt
        old_master_done = self.master.done
        if cpu.reset_n == 1 and cpu.halted == 0 and cpu.pc < len(cpu.program):
            op, addr, reg = cpu.program[cpu.pc]
            if op in ("READ", "WRITE"):
                self.log(f"CPU executes {op} 0x{addr:08X} $r{reg}")
            else:
                self.log(f"CPU executes {op}")

        for m in self.modules:
            m.step()

        if self.flash.next_flag == 1:
            self.log(f"SPI read issued, flash addr 0x{self.flash.next_addr:04X}")
        if sram.next_flag == 1:
            if sram.next_write == 1:
                self.log(f"SRAM write 0x{sram.next_addr:04X} <= 0x{sram.next_data:08X} by {sram.next_who}")
            else:
                self.log(f"SRAM read 0x{sram.next_addr:04X} by {sram.next_who}")
        if self.verifier.next_valid == 1:
            self.log("Ascon verification requested")
        if cpu.next_wb == 1:
            self.log(f"CPU $r{cpu.next_wb_reg} <= 0x{cpu.next_wb_val:08X}")

        for m in self.modules:
            m.clock_edge()
        self.cycle += 1

        if self.master.done == 1 and old_master_done == 0:
            self.log(f"SPI data ready, DATA = 0x{self.master.data:08X}")
        if sram.denied == 1:
            self.log("SRAM access DENIED, protected range")
        if self.verifier.resp_valid == 1:
            self.log("Ascon result: " + ("PASS" if self.verifier.resp_pass == 1 else "FAIL"))
        if b.state != old_state and not (old_state in QUIET_STATES and b.state in QUIET_STATES):
            self.log(f"BootROM {STATE_NAMES[old_state]} -> {STATE_NAMES[b.state]}")
        if b.unsecure_interrupt == 1 and old_irq == 0:
            self.log("UNSECURE_INT asserted, CPU stays in reset")
        if cpu.halted == 1 and old_halted == 0:
            self.log("CPU halted")

    def run(self, max_cycles: int) -> int:
        while self.cycle < max_cycles:
            if self.cpu.halted == 1 or self.bootrom.state == FAIL:
                break
            self.tick()
        return self.cycle

    def dump_trace(self, path: str) -> None:
        with open(path, "w") as f:
            f.write("\n".join(self.trace) + "\n")