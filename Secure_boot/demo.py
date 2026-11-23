import sys
from Top import Top, SECRET_VALUE

PROOF_ADDR = 0x200
MAX_CYCLES = 500


def show(trace: list) -> None:
    hidden = 0
    for line in trace:
        if "SPI" in line or "by bootrom" in line:
            hidden += 1
            continue
        print(line)
    print(f"({hidden} SPI and payload-copy lines hidden, see the full trace file)")


def secure_run() -> None:
    print("=== Secure run: valid_image.bin ===")
    top = Top("valid_image.bin")
    top.run(MAX_CYCLES)
    show(top.trace)
    top.dump_trace("trace_secure.txt")
    word = int.from_bytes(top.sram.read(PROOF_ADDR, 4), "little")
    result = "OK" if word == SECRET_VALUE else "WRONG"
    print(f"SRAM[0x{PROOF_ADDR:03X}] = 0x{word:08X}, expected 0x{SECRET_VALUE:08X}: {result}")
    print("full trace saved to trace_secure.txt")
    print()


def insecure_run() -> None:
    print("=== Insecure run: invalid_image.bin ===")
    top = Top("invalid_image.bin")
    top.run(MAX_CYCLES)
    show(top.trace)
    top.dump_trace("trace_insecure.txt")
    b = top.bootrom
    print(f"unsecure_interrupt = {b.unsecure_interrupt}, cpu_reset = {b.cpu_reset}")
    print("full trace saved to trace_insecure.txt")
    print()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "secure":
        secure_run()
    elif mode == "insecure":
        insecure_run()
    elif mode == "all":
        secure_run()
        insecure_run()
    else:
        print("usage: python demo.py [secure | insecure | all]")