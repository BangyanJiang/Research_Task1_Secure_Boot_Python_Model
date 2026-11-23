from Ascon_AEAD128 import verify


class AsconVerifier:
    def __init__(self, sram, key: bytes):
        self.sram = sram 
        self.key = key 
        self.rst()

    def rst(self) -> None:
        self.next_valid = 0     #request
        self.next_payload = b""
        self.next_nonce = b""
        self.next_tag = b""
        #output
        self.resp_valid = 0
        self.resp_pass = 0

    def issue_request(self, base_addr: int, size: int, nonce: bytes, provided_tag: bytes) -> None:
        self.next_valid = 1
        self.next_payload = self.sram.read(base_addr, size)
        self.next_nonce = nonce
        self.next_tag = provided_tag

    #combinational logic
    def step(self) -> None:
        pass

    def clock_edge(self) -> None:
        if self.next_valid == 1:
            self.resp_pass = int(verify(self.key, self.next_nonce, self.next_payload, self.next_tag))
            self.resp_valid = 1
        else:
            self.resp_valid = 0
        self.next_valid = 0