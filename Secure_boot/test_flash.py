import pytest
from spi_flash import Flash


def run_cycle(modules):
    for m in modules:
        m.step()
    for m in modules:
        m.clock_edge()


def make_flash():
    fl = Flash(64)
    fl.load_image(bytes(range(64)))     # 地址 i 里存的就是 i
    return fl


def test_read_is_little_endian():
    fl = make_flash()
    fl.request_read(0x08)
    run_cycle([fl])
    assert fl.done == 1
    assert fl.output == 0x0B0A0908


def test_no_result_before_clock_edge():
    fl = make_flash()
    fl.request_read(0x08)
    assert fl.done == 0                 # 请求刚发出，还没到时钟沿
    assert fl.output == 0


def test_done_is_one_cycle_pulse():
    fl = make_flash()
    fl.request_read(0x08)
    run_cycle([fl])
    assert fl.done == 1
    run_cycle([fl])
    assert fl.done == 0


def test_output_holds_after_done_drops():
    fl = make_flash()
    fl.request_read(0x08)
    run_cycle([fl])
    run_cycle([fl])
    assert fl.output == 0x0B0A0908


def test_back_to_back_reads():
    fl = make_flash()
    fl.request_read(0x00)
    run_cycle([fl])
    assert fl.output == 0x03020100
    fl.request_read(0x04)
    run_cycle([fl])
    assert fl.done == 1
    assert fl.output == 0x07060504


def test_rst_keeps_contents():
    fl = make_flash()
    fl.rst()                            # flash 断电不丢数据
    fl.request_read(0x08)
    run_cycle([fl])
    assert fl.output == 0x0B0A0908


def test_rst_clears_pending_request():
    fl = make_flash()
    fl.request_read(0x08)
    fl.rst()
    run_cycle([fl])
    assert fl.done == 0


def test_read_out_of_range():
    fl = make_flash()
    fl.request_read(62)                 # 62 ~ 65，越界
    with pytest.raises(IndexError):
        run_cycle([fl])