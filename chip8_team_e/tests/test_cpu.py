"""Unit tests for Team E's CHIP-8 CPU and 8XYC extra instruction."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chip8.cpu import Chip8CPU, reverse_bits_8


class TestChip8CPU(unittest.TestCase):
    def test_reverse_bits_8(self) -> None:
        self.assertEqual(reverse_bits_8(0xB3), 0xCD)
        self.assertEqual(reverse_bits_8(0x0F), 0xF0)
        self.assertEqual(reverse_bits_8(0xA2), 0x45)
        self.assertEqual(reverse_bits_8(0x00), 0x00)
        self.assertEqual(reverse_bits_8(0xFF), 0xFF)

    def test_extra_instruction_8xyc(self) -> None:
        cpu = Chip8CPU()
        # 61B3 (V1 = 0xB3), 821C (V2 = rev(V1))
        cpu.load_rom_bytes(bytes([0x61, 0xB3, 0x82, 0x1C]))
        cpu.step()
        cpu.step()
        self.assertEqual(cpu.V[1], 0xB3)
        self.assertEqual(cpu.V[2], 0xCD)

    def test_logic_clears_vf(self) -> None:
        cpu = Chip8CPU()
        # VF = 1, V0 = 0x0F, V1 = 0xF0, 8011 (OR) -> VF must be 0
        cpu.load_rom_bytes(bytes([0x6F, 0x01, 0x60, 0x0F, 0x61, 0xF0, 0x80, 0x11]))
        for _ in range(4):
            cpu.step()
        self.assertEqual(cpu.V[0], 0xFF)
        self.assertEqual(cpu.V[0xF], 0)

    def test_shift_uses_vy(self) -> None:
        cpu = Chip8CPU()
        # V1 = 0x03, 8016 (V0 = V1 >> 1, VF = 1)
        cpu.load_rom_bytes(bytes([0x61, 0x03, 0x80, 0x16]))
        cpu.step()
        cpu.step()
        self.assertEqual(cpu.V[0], 0x01)
        self.assertEqual(cpu.V[0xF], 0x01)

    def test_dxyn_clipping_and_collision(self) -> None:
        cpu = Chip8CPU()
        # Draw 0xFF at (60, 31): only 4 pixels wide and 1 row tall should be on
        rom = bytes([0xA2, 0x0A, 0x60, 60, 0x61, 31, 0xD0, 0x12, 0xD0, 0x12, 0xFF, 0xFF])
        cpu.load_rom_bytes(rom)
        cpu.step()  # ANNN
        cpu.step()  # V0=60
        cpu.step()  # V1=31
        cpu.step()  # D012 (no collision)
        self.assertEqual(cpu.V[0xF], 0)
        self.assertEqual(sum(cpu.display[31][60:64]), 4)
        cpu.step()  # D012 again (collision!)
        self.assertEqual(cpu.V[0xF], 1)
        self.assertEqual(sum(cpu.display[31][60:64]), 0)

    def test_8xyc_rom_passes(self) -> None:
        rom_path = Path(__file__).resolve().parent / "test_8xyc.ch8"
        cpu = Chip8CPU()
        cpu.load_rom(str(rom_path))
        for _ in range(100):
            cpu.step()
        # VE is error counter; must be 0
        self.assertEqual(cpu.V[0xE], 0)


if __name__ == "__main__":
    unittest.main()
