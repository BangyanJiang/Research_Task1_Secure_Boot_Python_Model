from spi_master import reg_addr, reg_cmd, reg_flag, reg_data, cmd_read

MANIFEST_ADDR = 0
MANIFEST_BYTES = 40
MANIFEST_WORDS = 10
WORD_BYTES = 4

FLAG_DONE = 2
FLAG_ERROR = 4

#localparam
MAN_ISSUE = 0
MAN_WAIT = 1
CHECK = 2
COPY_ISSUE = 3
COPY_WAIT = 4
VERIFY = 5
VERIFY_WAIT = 6
PASS = 7
FAIL = 8


class BootRomController:
    def __init__(self, master, sram, verifier, flash_size: int, payload_base: int, max_payload: int):
        self.master = master
        self.sram = sram
        self.verifier = verifier
        self.flash_size = flash_size
        self.payload_base = payload_base
        self.max_payload = max_payload
        self.rst()

    def rst(self) -> None:
        self.next_state = MAN_ISSUE
        self.next_index = 0
        self.next_mwrite = 0
        self.next_mword = 0
        self.state = MAN_ISSUE
        self.index = 0
        self.manifest = bytearray(MANIFEST_BYTES)
        self.cpu_reset = 1
        self.post_boot_verified = 0
        self.entry_pc = 0
        self.unsecure_interrupt = 0

    def payload_offset(self) -> int:
        return int.from_bytes(self.manifest[0:4], "little")

    def payload_size(self) -> int:
        return int.from_bytes(self.manifest[4:8], "little")

    def nonce(self) -> bytes:
        return bytes(self.manifest[8:24])

    def tag(self) -> bytes:
        return bytes(self.manifest[24:40])

    def manifest_checker(self) -> bool:
        off = self.payload_offset()
        size = self.payload_size()
        return (size > 0
                and size % WORD_BYTES == 0
                and off % WORD_BYTES == 0
                and off >= MANIFEST_BYTES
                and off + size <= self.flash_size
                and size <= self.max_payload)

    def issue_spi_read(self, flash_addr: int) -> None:
        self.master.apply_register_write(reg_addr, flash_addr)
        self.master.apply_register_write(reg_cmd, cmd_read)

    def issue_sram_write(self, addr: int, word: int) -> None:
        self.sram.request_write(addr, word, "bootrom")

    def request_ascon(self) -> None:
        self.verifier.issue_request(self.payload_base, self.payload_size(), self.nonce(), self.tag())

    def step(self) -> None:
        self.next_state = self.state
        self.next_index = self.index
        self.next_mwrite = 0

        if self.state == MAN_ISSUE:
            self.issue_spi_read(MANIFEST_ADDR + self.index * WORD_BYTES)
            self.next_state = MAN_WAIT

        elif self.state == MAN_WAIT:
            flag = self.master.read_register(reg_flag)
            if flag & FLAG_ERROR:
                self.next_state = FAIL
            elif flag & FLAG_DONE:
                self.next_mwrite = 1
                self.next_mword = self.master.read_register(reg_data)
                if self.index == MANIFEST_WORDS - 1:
                    self.next_index = 0
                    self.next_state = CHECK
                else:
                    self.next_index = self.index + 1
                    self.next_state = MAN_ISSUE

        elif self.state == CHECK:
            if self.manifest_checker():
                self.next_state = COPY_ISSUE
            else:
                self.next_state = FAIL

        elif self.state == COPY_ISSUE:
            self.issue_spi_read(self.payload_offset() + self.index * WORD_BYTES)
            self.next_state = COPY_WAIT

        elif self.state == COPY_WAIT:
            flag = self.master.read_register(reg_flag)
            if flag & FLAG_ERROR:
                self.next_state = FAIL
            elif flag & FLAG_DONE:
                word = self.master.read_register(reg_data)
                self.issue_sram_write(self.payload_base + self.index * WORD_BYTES, word)
                if (self.index + 1) * WORD_BYTES == self.payload_size():
                    self.next_index = 0
                    self.next_state = VERIFY
                else:
                    self.next_index = self.index + 1
                    self.next_state = COPY_ISSUE

        elif self.state == VERIFY:
            self.request_ascon()
            self.next_state = VERIFY_WAIT

        elif self.state == VERIFY_WAIT:
            if self.verifier.resp_valid == 1:
                if self.verifier.resp_pass == 1:
                    self.next_state = PASS
                else:
                    self.next_state = FAIL

    def clock_edge(self) -> None:
        if self.next_mwrite == 1:
            start = self.index * WORD_BYTES
            self.manifest[start:start + WORD_BYTES] = self.next_mword.to_bytes(WORD_BYTES, "little")

        self.state = self.next_state
        self.index = self.next_index

        if self.state == PASS:
            self.post_boot_verified = 1
            self.cpu_reset = 0
            self.entry_pc = self.payload_base
        if self.state == FAIL:
            self.unsecure_interrupt = 1

        self.next_mwrite = 0