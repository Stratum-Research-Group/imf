# tests/test_rtl_functional_equivalence.py
import pytest
from rtl.verify_rtl_simulation import (
    SimOrthoplexPE,
    SimDualVortexCrossbar,
    SimCayleyInverter,
    SimFlashCayleyAttentionCore,
    SimTtUmImfOrthoplexTile,
    SimUserProjectWrapper,
)

def test_sim_orthoplex_pe_ternary_and_l1():
    pe = SimOrthoplexPE()
    # Cycle 1: +100
    pe.step(True, False, 1, 100, 0)
    assert pe.acc == 100
    # Cycle 2: -50
    pe.step(True, False, 3, 50, 0)
    assert pe.acc == 50
    # Cycle 3: NOP
    pe.step(True, False, 0, 99, 0)
    assert pe.acc == 50
    # Cycle 4: L1 mode (|100 - 30| = 70) -> 50 + 70 = 120
    pe.step(True, True, 0, 100, 30)
    assert pe.acc == 120

def test_sim_dual_vortex_crossbar():
    cb = SimDualVortexCrossbar()
    out, valid = cb.step(True, 0xAAAAAAAAAAAAAAAA, 0x5555555555555555)
    assert valid is True
    assert out == 0xFFFFFFFFFFFFFFFF
    # Strobe false
    out2, valid2 = cb.step(False, 0xAAAAAAAAAAAAAAAA, 0x5555555555555555)
    assert valid2 is False

def test_sim_cayley_inverter():
    inv = SimCayleyInverter()
    r00, r01, v = inv.step(True, 16)  # w = 16/256 = 1/16
    assert v is True
    assert r00 == 255
    assert r01 == -32

def test_sim_flash_cayley_attention():
    attn = SimFlashCayleyAttentionCore()
    q = [256] * 8  # 1.0 in Q8.8
    k = [128] * 8  # 0.5 in Q8.8
    dot, max_s, vacc, v_out = attn.step(True, q, k, 256)
    assert v_out is True
    assert max_s == 1024

def test_sim_tt_um_imf_orthoplex_tile():
    tile = SimTtUmImfOrthoplexTile()
    out_b = tile.step(ui_in=0x05, uio_in=42, ena=True)
    assert out_b == 42

def test_sim_user_project_wrapper_wishbone():
    wrap = SimUserProjectWrapper()
    # Write to PE 0
    wrap.wishbone_cycle(cyc=True, stb=True, we=True, addr=0x3000, dat_i=64)
    # Read back from PE 0
    dat_o, ack = wrap.wishbone_cycle(cyc=True, stb=True, we=False, addr=0x3000, dat_i=0)
    assert ack is True
    assert dat_o == 64
