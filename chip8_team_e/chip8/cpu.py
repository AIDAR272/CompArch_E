"""CHIP-8 CPU core for Team E (COMP 3021 Computer Architecture).

Lead: Aidar Nasirov (CPU)
Variant Sheet Team E:
  - Extra instruction: 8XYC -> VX = the bits of VY in reverse order
  - DXYN cost per row (Week 3): 3 cycles (total DXYN = 1 + 3 * N)
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, List, Optional


FONTSET = [
    0xF0, 0x90, 0x90, 0x90, 0xF0,  # 0
    0x20, 0x60, 0x20, 0x20, 0x70,  # 1
    0xF0, 0x10, 0xF0, 0x80, 0xF0,  # 2
    0xF0, 0x10, 0xF0, 0x10, 0xF0,  # 3
    0x90, 0x90, 0xF0, 0x10, 0x10,  # 4
    0xF0, 0x80, 0xF0, 0x10, 0xF0,  # 5
    0xF0, 0x80, 0xF0, 0x90, 0xF0,  # 6
    0xF0, 0x10, 0x20, 0x40, 0x40,  # 7
    0xF0, 0x90, 0xF0, 0x90, 0xF0,  # 8
    0xF0, 0x90, 0xF0, 0x10, 0xF0,  # 9
    0xF0, 0x90, 0xF0, 0x90, 0x90,  # A
    0xE0, 0x90, 0xE0, 0x90, 0xE0,  # B
    0xF0, 0x80, 0x80, 0x80, 0xF0,  # C
    0xE0, 0x90, 0x90, 0x90, 0xE0,  # D
    0xF0, 0x80, 0xF0, 0x80, 0xF0,  # E
    0xF0, 0x80, 0xF0, 0x80, 0x80,  # F
]


def reverse_bits_8(val: int) -> int:
    """Reverse the 8 bits of an unsigned byte (used by Team E instruction 8XYC)."""
    val &= 0xFF
    res = 0
    for _ in range(8):
        res = (res << 1) | (val & 1)
        val >>= 1
    return res


@dataclass
class ExecutionStats:
    """Tracks Week 3 architectural metrics during execution."""

    total_instructions: int = 0
    arith_logic_count: int = 0
    data_transfer_count: int = 0
    control_count: int = 0
    total_cycles: int = 0
    taken_branch_skips: int = 0
    load_use_stalls: int = 0
    memory_trace: List[int] = field(default_factory=list)
    record_trace: bool = False


class Chip8CPU:
    """Complete CHIP-8 virtual machine state and fetch-decode-execute engine."""

    WIDTH = 64
    HEIGHT = 32
    FONT_START = 0x050
    ROM_START = 0x200

    def __init__(self, trace: bool = False, profile: bool = False, seed: int = 42) -> None:
        self.trace = trace
        self.rng = random.Random(seed)
        self.stats = ExecutionStats(record_trace=profile)
        self._last_loaded_regs: set[int] = set()
        self._rom_bytes: bytes = b""
        self.reset()

    def reset(self) -> None:
        """Reset machine state and reload fontset (and ROM if previously loaded)."""
        self.memory = bytearray(4096)
        self.V = [0] * 16
        self.I = 0
        self.PC = self.ROM_START
        self.stack: List[int] = []
        self.delay_timer = 0
        self.sound_timer = 0
        self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]
        self.keypad = [0] * 16
        self.waiting_for_key: Optional[int] = None
        self._last_loaded_regs = set()

        for idx, byte in enumerate(FONTSET):
            self.memory[self.FONT_START + idx] = byte

        if self._rom_bytes:
            self._write_rom(self._rom_bytes)

    def _write_rom(self, data: bytes) -> None:
        if len(data) > 4096 - self.ROM_START:
            raise ValueError(f"ROM too large ({len(data)} bytes; max {4096 - self.ROM_START}).")
        for idx, byte in enumerate(data):
            self.memory[self.ROM_START + idx] = byte

    def load_rom_bytes(self, data: bytes) -> None:
        """Load raw ROM bytes into memory starting at 0x200."""
        self._rom_bytes = bytes(data)
        self.reset()

    def load_rom(self, path: str) -> None:
        """Load a .ch8 ROM file from disk."""
        with open(path, "rb") as f:
            self.load_rom_bytes(f.read())

    def tick_timers(self) -> None:
        """Decrement delay and sound timers at 60 Hz."""
        if self.delay_timer > 0:
            self.delay_timer -= 1
        if self.sound_timer > 0:
            self.sound_timer -= 1

    def set_key(self, key_index: int, pressed: bool) -> None:
        """Update keypad state and unblock FX0A if waiting for a key."""
        if not (0 <= key_index <= 15):
            return
        self.keypad[key_index] = 1 if pressed else 0
        if pressed and self.waiting_for_key is not None:
            self.V[self.waiting_for_key] = key_index
            self._last_loaded_regs = {self.waiting_for_key}
            self.waiting_for_key = None

    def _record_mem(self, addr: int) -> None:
        if self.stats.record_trace:
            self.stats.memory_trace.append(addr & 0xFFF)

    def step(self) -> int:
        """Execute one fetch-decode-execute cycle and return the fetched opcode."""
        if self.waiting_for_key is not None:
            return 0x0000

        pc_before = self.PC
        self._record_mem(pc_before)
        self._record_mem(pc_before + 1)

        opcode = (self.memory[self.PC] << 8) | self.memory[self.PC + 1]
        self.PC = (self.PC + 2) & 0xFFF

        op_hi = (opcode & 0xF000) >> 12
        x = (opcode & 0x0F00) >> 8
        y = (opcode & 0x00F0) >> 4
        n = opcode & 0x000F
        nn = opcode & 0x00FF
        nnn = opcode & 0x0FFF

        if self.trace:
            regs = " ".join(f"V{i:X}={self.V[i]:02X}" for i in range(16))
            print(f"PC={pc_before:03X} OP={opcode:04X} I={self.I:03X} {regs}")

        # Determine source registers read by this instruction for load-use hazard check
        src_regs = self._get_source_regs(opcode, op_hi, x, y, n, nn)
        if src_regs & self._last_loaded_regs:
            self.stats.load_use_stalls += 1
        new_loaded_regs: set[int] = set()

        self.stats.total_instructions += 1
        taken_branch = False

        if opcode == 0x00E0:
            # 00E0: Clear screen
            self.display = [[0] * self.WIDTH for _ in range(self.HEIGHT)]
            self.stats.data_transfer_count += 1
            self.stats.total_cycles += 1
        elif opcode == 0x00EE:
            # 00EE: Return from subroutine
            if self.stack:
                self.PC = self.stack.pop()
            self.stats.control_count += 1
            self.stats.total_cycles += 3
            taken_branch = True
        elif op_hi == 0x0:
            # 0NNN: Ignore
            self.stats.control_count += 1
            self.stats.total_cycles += 1
        elif op_hi == 0x1:
            # 1NNN: Jump to NNN
            self.PC = nnn
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            taken_branch = True
        elif op_hi == 0x2:
            # 2NNN: Call subroutine at NNN
            if len(self.stack) < 16:
                self.stack.append(self.PC)
            self.PC = nnn
            self.stats.control_count += 1
            self.stats.total_cycles += 3
            taken_branch = True
        elif op_hi == 0x3:
            # 3XNN: Skip next instruction if VX == NN
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            if self.V[x] == nn:
                self.PC = (self.PC + 2) & 0xFFF
                taken_branch = True
        elif op_hi == 0x4:
            # 4XNN: Skip next instruction if VX != NN
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            if self.V[x] != nn:
                self.PC = (self.PC + 2) & 0xFFF
                taken_branch = True
        elif op_hi == 0x5 and n == 0x0:
            # 5XY0: Skip next instruction if VX == VY
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            if self.V[x] == self.V[y]:
                self.PC = (self.PC + 2) & 0xFFF
                taken_branch = True
        elif op_hi == 0x6:
            # 6XNN: VX = NN
            self.V[x] = nn
            self.stats.arith_logic_count += 1
            self.stats.total_cycles += 1
        elif op_hi == 0x7:
            # 7XNN: VX = VX + NN (no carry flag)
            self.V[x] = (self.V[x] + nn) & 0xFF
            self.stats.arith_logic_count += 1
            self.stats.total_cycles += 1
        elif op_hi == 0x8:
            self.stats.arith_logic_count += 1
            self.stats.total_cycles += 1
            if n == 0x0:
                self.V[x] = self.V[y]
            elif n == 0x1:
                self.V[x] = (self.V[x] | self.V[y]) & 0xFF
                self.V[0xF] = 0
            elif n == 0x2:
                self.V[x] = (self.V[x] & self.V[y]) & 0xFF
                self.V[0xF] = 0
            elif n == 0x3:
                self.V[x] = (self.V[x] ^ self.V[y]) & 0xFF
                self.V[0xF] = 0
            elif n == 0x4:
                total = self.V[x] + self.V[y]
                self.V[x] = total & 0xFF
                self.V[0xF] = 1 if total > 0xFF else 0
            elif n == 0x5:
                no_borrow = 1 if self.V[x] >= self.V[y] else 0
                self.V[x] = (self.V[x] - self.V[y]) & 0xFF
                self.V[0xF] = no_borrow
            elif n == 0x6:
                lsb = self.V[y] & 0x1
                self.V[x] = (self.V[y] >> 1) & 0xFF
                self.V[0xF] = lsb
            elif n == 0x7:
                no_borrow = 1 if self.V[y] >= self.V[x] else 0
                self.V[x] = (self.V[y] - self.V[x]) & 0xFF
                self.V[0xF] = no_borrow
            elif n == 0xC:
                # Team E extra instruction: 8XYC -> VX = bits of VY in reverse order
                self.V[x] = reverse_bits_8(self.V[y])
            elif n == 0xE:
                msb = (self.V[y] >> 7) & 0x1
                self.V[x] = (self.V[y] << 1) & 0xFF
                self.V[0xF] = msb
        elif op_hi == 0x9 and n == 0x0:
            # 9XY0: Skip next instruction if VX != VY
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            if self.V[x] != self.V[y]:
                self.PC = (self.PC + 2) & 0xFFF
                taken_branch = True
        elif op_hi == 0xA:
            # ANNN: I = NNN
            self.I = nnn
            self.stats.data_transfer_count += 1
            self.stats.total_cycles += 1
        elif op_hi == 0xB:
            # BNNN: Jump to NNN + V0
            self.PC = (nnn + self.V[0]) & 0xFFF
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            taken_branch = True
        elif op_hi == 0xC:
            # CXNN: VX = random byte AND NN
            self.V[x] = self.rng.randint(0, 255) & nn
            self.stats.arith_logic_count += 1
            self.stats.total_cycles += 1
        elif op_hi == 0xD:
            # DXYN: Draw sprite at (VX, VY), 8 wide, N rows tall, clipped at edges
            start_x = self.V[x] % self.WIDTH
            start_y = self.V[y] % self.HEIGHT
            self.V[0xF] = 0
            for row in range(n):
                py = start_y + row
                if py >= self.HEIGHT:
                    break
                addr = (self.I + row) & 0xFFF
                self._record_mem(addr)
                sprite_byte = self.memory[addr]
                for col in range(8):
                    px = start_x + col
                    if px >= self.WIDTH:
                        break
                    if sprite_byte & (0x80 >> col):
                        if self.display[py][px] == 1:
                            self.V[0xF] = 1
                        self.display[py][px] ^= 1
            self.stats.data_transfer_count += 1
            # Team E DXYN cost: 1 cycle + 3 cycles per row
            self.stats.total_cycles += 1 + 3 * n
        elif op_hi == 0xE:
            self.stats.control_count += 1
            self.stats.total_cycles += 2
            key = self.V[x] & 0xF
            if nn == 0x9E and self.keypad[key] == 1:
                self.PC = (self.PC + 2) & 0xFFF
                taken_branch = True
            elif nn == 0xA1 and self.keypad[key] == 0:
                self.PC = (self.PC + 2) & 0xFFF
                taken_branch = True
        elif op_hi == 0xF:
            if nn == 0x07:
                self.V[x] = self.delay_timer & 0xFF
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1
                new_loaded_regs.add(x)
            elif nn == 0x0A:
                pressed_key = next((k for k, v in enumerate(self.keypad) if v == 1), None)
                if pressed_key is not None:
                    self.V[x] = pressed_key
                    new_loaded_regs.add(x)
                else:
                    self.waiting_for_key = x
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1
            elif nn == 0x15:
                self.delay_timer = self.V[x]
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1
            elif nn == 0x18:
                self.sound_timer = self.V[x]
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1
            elif nn == 0x1E:
                self.I = (self.I + self.V[x]) & 0xFFF
                self.stats.arith_logic_count += 1
                self.stats.total_cycles += 1
            elif nn == 0x29:
                self.I = (self.FONT_START + (self.V[x] & 0xF) * 5) & 0xFFF
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1
            elif nn == 0x33:
                val = self.V[x]
                self._record_mem(self.I)
                self._record_mem(self.I + 1)
                self._record_mem(self.I + 2)
                self.memory[self.I & 0xFFF] = val // 100
                self.memory[(self.I + 1) & 0xFFF] = (val // 10) % 10
                self.memory[(self.I + 2) & 0xFFF] = val % 10
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1 + 3
            elif nn == 0x55:
                for idx in range(x + 1):
                    addr = (self.I + idx) & 0xFFF
                    self._record_mem(addr)
                    self.memory[addr] = self.V[idx]
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1 + (x + 1)
            elif nn == 0x65:
                for idx in range(x + 1):
                    addr = (self.I + idx) & 0xFFF
                    self._record_mem(addr)
                    self.V[idx] = self.memory[addr]
                    new_loaded_regs.add(idx)
                self.stats.data_transfer_count += 1
                self.stats.total_cycles += 1 + (x + 1)

        if taken_branch:
            self.stats.taken_branch_skips += 1
        self._last_loaded_regs = new_loaded_regs
        return opcode

    @staticmethod
    def _get_source_regs(opcode: int, op_hi: int, x: int, y: int, n: int, nn: int) -> set[int]:
        """Return the set of Vx/Vy registers read by the given instruction."""
        if op_hi in (0x3, 0x4, 0x7):
            return {x}
        if op_hi in (0x5, 0x9, 0xD):
            return {x, y}
        if op_hi == 0x8:
            if n in (0x0, 0x6, 0xC, 0xE):
                return {y}
            return {x, y}
        if op_hi == 0xB:
            return {0}
        if op_hi == 0xE:
            return {x}
        if op_hi == 0xF:
            if nn in (0x15, 0x18, 0x1E, 0x29, 0x33):
                return {x}
            if nn == 0x55:
                return set(range(x + 1))
        return set()

    def render_ascii(self) -> str:
        """Render the 64x32 display as ASCII text (useful for Week 1 & headless tests)."""
        return "\n".join(
            "".join("#" if px else "." for px in row) for row in self.display
        )
