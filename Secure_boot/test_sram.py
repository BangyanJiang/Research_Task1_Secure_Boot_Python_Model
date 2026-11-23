import pytest
from sram import Sram

SIZE = 0x1000
SECRET_START = 0x100
SECRET_END = 0x10F
SECRET = 0xC0DEF00D


def run_cycle(modules):
    for m in modules:
        m.step()
    for m in modules:
        m.clock_edge()


def make_sram():
    s = Sram(SIZE, SECRET_START, SECRET_END)
    s.write(SECRET_START, SECRET.to_bytes(4, "little"))
    return s


def read_word(s, addr, who):
    s.request_read(addr, who)
    run_cycle([s])
    return s.output


# ---------- 普通读写 ----------

def test_write_then_read():
    s = make_sram()
    s.request_write(0x400, 0x12345678, "bootrom")
    run_cycle([s])
    assert read_word(s, 0x400, "bootrom") == 0x12345678


def test_write_is_little_endian():
    s = make_sram()
    s.request_write(0x400, 0x12345678, "bootrom")
    run_cycle([s])
    assert s.read(0x400, 4) == b"\x78\x56\x34\x12"


def test_done_only_for_read():
    s = make_sram()
    s.request_write(0x400, 1, "bootrom")
    run_cycle([s])
    assert s.done == 0
    s.request_read(0x400, "bootrom")
    run_cycle([s])
    assert s.done == 1


def test_done_is_one_cycle_pulse():
    s = make_sram()
    s.request_read(0x400, "bootrom")
    run_cycle([s])
    run_cycle([s])
    assert s.done == 0


def test_rst_clears_contents():
    s = make_sram()
    s.rst()                             # SRAM 断电丢数据
    assert s.read(SECRET_START, 4) == bytes(4)


# ---------- ROM 阶段 ----------

def test_rom_phase_bootrom_can_read_secret():
    s = make_sram()
    assert read_word(s, SECRET_START, "bootrom") == SECRET
    assert s.denied == 0


def test_rom_phase_cpu_denied():
    s = make_sram()
    assert read_word(s, SECRET_START, "cpu") == 0
    assert s.denied == 1
    assert s.done == 1                  # 被拒绝也要给回应，CPU 不会卡住


def test_denied_write_does_not_change_memory():
    s = make_sram()
    s.request_write(SECRET_START, 0xBAD, "cpu")
    run_cycle([s])
    assert s.denied == 1
    assert s.read(SECRET_START, 4) == SECRET.to_bytes(4, "little")


def test_read_crossing_start_denied():
    s = make_sram()
    read_word(s, SECRET_START - 2, "cpu")      # 后两个字节在保护区
    assert s.denied == 1


def test_read_crossing_end_denied():
    s = make_sram()
    read_word(s, SECRET_END, "cpu")            # 第一个字节在保护区
    assert s.denied == 1


def test_words_just_outside_allowed():
    s = make_sram()
    read_word(s, SECRET_START - 4, "cpu")
    assert s.denied == 0
    read_word(s, SECRET_END + 1, "cpu")
    assert s.denied == 0


def test_denied_is_one_cycle_pulse():
    s = make_sram()
    read_word(s, SECRET_START, "cpu")
    run_cycle([s])
    assert s.denied == 0


# ---------- CPU 阶段 ----------

def test_verified_cpu_can_copy_secret():
    s = make_sram()
    s.set_boot_state(0, 1)
    word = read_word(s, SECRET_START, "cpu")
    s.request_write(0x200, word, "cpu")
    run_cycle([s])
    assert read_word(s, 0x200, "cpu") == SECRET


def test_unverified_cpu_denied():
    s = make_sram()
    s.set_boot_state(0, 0)
    assert read_word(s, SECRET_START, "cpu") == 0
    assert s.denied == 1


def test_bootrom_locked_out_after_handoff_if_unverified():
    s = make_sram()
    s.set_boot_state(0, 0)
    read_word(s, SECRET_START, "bootrom")
    assert s.denied == 1


def test_unverified_cpu_can_still_use_normal_memory():
    s = make_sram()
    s.set_boot_state(0, 0)
    s.request_write(0x400, 5, "cpu")
    run_cycle([s])
    assert read_word(s, 0x400, "cpu") == 5
    assert s.denied == 0