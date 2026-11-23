import pytest
from spi_flash import Flash
from spi_master import Master, reg_addr, reg_cmd, reg_flag, reg_data, cmd_read

IDLE, BUSY, READY, ERROR = 0, 1, 2, 4


def run_cycle(modules):
    for m in modules:
        m.step()
    for m in modules:
        m.clock_edge()


def make_system():
    fl = Flash(0x100)
    fl.load_image(bytes(range(0x100)))
    m = Master(fl)
    return fl, m


def start_read(m, addr):
    m.apply_register_write(reg_addr, addr)
    m.apply_register_write(reg_cmd, cmd_read)


def test_idle_after_reset():
    _, m = make_system()
    assert m.read_register(reg_flag) == IDLE


def test_busy_right_after_command():
    _, m = make_system()
    start_read(m, 0x40)
    assert m.read_register(reg_flag) == BUSY


@pytest.mark.parametrize("reverse", [False, True])
def test_full_read_timing(reverse):
    fl, m = make_system()
    mods = [fl, m] if reverse else [m, fl]      # 两种顺序结果必须一样
    start_read(m, 0x40)
    run_cycle(mods)                             # 第 N 拍
    assert m.read_register(reg_flag) == BUSY
    run_cycle(mods)                             # 第 N+1 拍
    assert m.read_register(reg_flag) == READY
    assert m.read_register(reg_data) == 0x43424140


def test_addr_register_updates_at_edge():
    fl, m = make_system()
    m.apply_register_write(reg_addr, 0x20)
    assert m.read_register(reg_addr) == 0
    run_cycle([m, fl])
    assert m.read_register(reg_addr) == 0x20


def test_command_while_busy_sets_error():
    fl, m = make_system()
    start_read(m, 0x40)
    run_cycle([m, fl])
    m.apply_register_write(reg_cmd, cmd_read)  # 还在等，又发命令
    run_cycle([m, fl])
    assert m.read_register(reg_flag) & ERROR
    assert m.read_register(reg_data) == 0x43424140   # 第一次读不受影响


def test_bad_command_sets_error():
    fl, m = make_system()
    m.apply_register_write(reg_cmd, 7)
    run_cycle([m, fl])
    assert m.read_register(reg_flag) == ERROR


def test_two_reads_in_a_row():
    fl, m = make_system()
    mods = [m, fl]
    start_read(m, 0x10)
    run_cycle(mods)
    run_cycle(mods)
    assert m.read_register(reg_data) == 0x13121110
    start_read(m, 0x20)
    assert m.read_register(reg_flag) & BUSY    # 旧的 done 还没清，但 busy 已经亮了
    run_cycle(mods)
    assert m.read_register(reg_flag) == BUSY   # 时钟沿以后 done 清掉了
    run_cycle(mods)
    assert m.read_register(reg_data) == 0x23222120


def test_unknown_register_reads_zero():
    _, m = make_system()
    assert m.read_register(0x30) == 0


def test_rst_returns_to_idle():
    fl, m = make_system()
    start_read(m, 0x40)
    run_cycle([m, fl])
    m.rst()
    assert m.read_register(reg_flag) == IDLE