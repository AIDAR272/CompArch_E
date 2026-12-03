"""
chip8.py - the CHIP-8 machine (CPU, memory, registers, timers, display, keys).

No graphics here: this file only models the computer. main.py draws it.
Follows the opcode table in the project handout (COSMAC-style behaviour).
"""
import random

FONT = [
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

FONT_ADDR = 0x050
ROM_ADDR = 0x200
WIDTH, HEIGHT = 64, 32


class Chip8:
    def __init__(self, trace=False):
        self.trace = trace
        self.reset_state()
        self.rom = b""

    # ------------------------------------------------------------------
    # machine state
    # ------------------------------------------------------------------
    def reset_state(self):
        self.mem = [0] * 4096
        self.V = [0] * 16
        self.I = 0
        self.pc = ROM_ADDR
        self.stack = []                 # up to 16 return addresses
        self.delay = 0
        self.sound = 0
        self.display = [0] * (WIDTH * HEIGHT)
        self.keys = [False] * 16
        self.drew = False               # set when DXYN runs (display wait)
        self.wait_key = None            # state for FX0A
        self.mem[FONT_ADDR:FONT_ADDR + len(FONT)] = FONT

    def load_rom(self, path):
        with open(path, "rb") as f:
            self.rom = f.read()
        self.load_bytes(self.rom)

    def load_bytes(self, data):
        self.rom = bytes(data)
        self.mem[ROM_ADDR:ROM_ADDR + len(data)] = list(data)

    def reset(self):
        """Reset key: restart the same game from the beginning."""
        self.reset_state()
        self.load_bytes(self.rom)

    def tick_timers(self):
        """Called once per frame (60 Hz), NOT once per instruction."""
        if self.delay > 0:
            self.delay -= 1
        if self.sound > 0:
            self.sound -= 1

    # ------------------------------------------------------------------
    # one fetch-decode-execute cycle
    # ------------------------------------------------------------------
    def step(self):
        self.drew = False
        pc_before = self.pc

        # FETCH
        op = (self.mem[self.pc] << 8) | self.mem[self.pc + 1]
        self.pc = (self.pc + 2) & 0xFFF

        # DECODE
        t = op >> 12
        x = (op >> 8) & 0xF
        y = (op >> 4) & 0xF
        n = op & 0xF
        nn = op & 0xFF
        nnn = op & 0xFFF
        V = self.V

        if self.trace:
            regs = " ".join(f"{r:02X}" for r in V)
            print(f"PC={pc_before:03X} OP={op:04X} I={self.I:03X} V=[{regs}]")

        # EXECUTE
        if t == 0x0:
            if op == 0x00E0:
                self.display = [0] * (WIDTH * HEIGHT)
            elif op == 0x00EE:
                self.pc = self.stack.pop() if self.stack else self.pc
            # 0NNN: ignored
        elif t == 0x1:
            self.pc = nnn
        elif t == 0x2:
            if len(self.stack) < 16:
                self.stack.append(self.pc)
            self.pc = nnn
        elif t == 0x3:
            if V[x] == nn:
                self.pc = (self.pc + 2) & 0xFFF
        elif t == 0x4:
            if V[x] != nn:
                self.pc = (self.pc + 2) & 0xFFF
        elif t == 0x5:
            if n == 0 and V[x] == V[y]:
                self.pc = (self.pc + 2) & 0xFFF
        elif t == 0x6:
            V[x] = nn
        elif t == 0x7:
            V[x] = (V[x] + nn) & 0xFF          # no carry flag
        elif t == 0x8:
            self.alu(x, y, n, op)
        elif t == 0x9:
            if n == 0 and V[x] != V[y]:
                self.pc = (self.pc + 2) & 0xFFF
        elif t == 0xA:
            self.I = nnn
        elif t == 0xB:
            self.pc = (nnn + V[0]) & 0xFFF
        elif t == 0xC:
            V[x] = random.randint(0, 255) & nn
        elif t == 0xD:
            self.draw(x, y, n)
        elif t == 0xE:
            k = V[x] & 0xF
            if nn == 0x9E and self.keys[k]:
                self.pc = (self.pc + 2) & 0xFFF
            elif nn == 0xA1 and not self.keys[k]:
                self.pc = (self.pc + 2) & 0xFFF
        elif t == 0xF:
            self.misc(x, nn, op)
        return op

    # ------------------------------------------------------------------
    def alu(self, x, y, n, op):
        V = self.V
        if n == 0x0:
            V[x] = V[y]
        elif n == 0x1:
            V[x] |= V[y]
            V[0xF] = 0
        elif n == 0x2:
            V[x] &= V[y]
            V[0xF] = 0
        elif n == 0x3:
            V[x] ^= V[y]
            V[0xF] = 0
        elif n == 0x4:
            s = V[x] + V[y]
            V[x] = s & 0xFF
            V[0xF] = 1 if s > 0xFF else 0      # flag is written LAST
        elif n == 0x5:
            flag = 1 if V[x] >= V[y] else 0
            V[x] = (V[x] - V[y]) & 0xFF
            V[0xF] = flag
        elif n == 0x6:
            v = V[y]
            V[x] = v >> 1
            V[0xF] = v & 1
        elif n == 0x7:
            flag = 1 if V[y] >= V[x] else 0
            V[x] = (V[y] - V[x]) & 0xFF
            V[0xF] = flag
        elif n == 0xE:
            v = V[y]
            V[x] = (v << 1) & 0xFF
            V[0xF] = (v >> 7) & 1
        else:
            self.unknown(op)

    def draw(self, x, y, n):
        """DXYN: XOR an 8xN sprite at (VX, VY). Start wraps, edges clip."""
        px = self.V[x] % WIDTH
        py = self.V[y] % HEIGHT
        collision = 0
        for row in range(n):
            sy = py + row
            if sy >= HEIGHT:
                break                           # cut off at the bottom
            byte = self.mem[(self.I + row) & 0xFFF]
            for bit in range(8):
                sx = px + bit
                if sx >= WIDTH:
                    break                       # cut off at the right
                if byte & (0x80 >> bit):
                    idx = sy * WIDTH + sx
                    if self.display[idx]:
                        collision = 1
                    self.display[idx] ^= 1
        self.V[0xF] = collision
        self.drew = True

    def misc(self, x, nn, op):
        V = self.V
        if nn == 0x07:
            V[x] = self.delay
        elif nn == 0x0A:
            # Wait for a key to be pressed AND released, then store it.
            if self.wait_key is None:
                for k in range(16):
                    if self.keys[k]:
                        self.wait_key = k
                        break
                self.pc = (self.pc - 2) & 0xFFF     # repeat this instruction
            elif self.keys[self.wait_key]:
                self.pc = (self.pc - 2) & 0xFFF     # still held down
            else:
                V[x] = self.wait_key
                self.wait_key = None
        elif nn == 0x15:
            self.delay = V[x]
        elif nn == 0x18:
            self.sound = V[x]
        elif nn == 0x1E:
            self.I = (self.I + V[x]) & 0xFFF
        elif nn == 0x29:
            self.I = FONT_ADDR + (V[x] & 0xF) * 5
        elif nn == 0x33:
            v = V[x]
            self.mem[self.I & 0xFFF] = v // 100
            self.mem[(self.I + 1) & 0xFFF] = (v // 10) % 10
            self.mem[(self.I + 2) & 0xFFF] = v % 10
        elif nn == 0x55:
            for i in range(x + 1):
                self.mem[(self.I + i) & 0xFFF] = V[i]
            self.I = (self.I + x + 1) & 0xFFF
        elif nn == 0x65:
            for i in range(x + 1):
                V[i] = self.mem[(self.I + i) & 0xFFF]
            self.I = (self.I + x + 1) & 0xFFF
        else:
            self.unknown(op)

    # ------------------------------------------------------------------
    def unknown(self, op):
        """TODO: put your team's EXTRA INSTRUCTION from the variant sheet
        here. Decode it in step()/alu()/misc() and call this only for
        really unknown opcodes."""
        print(f"Unknown opcode {op:04X} at {(self.pc - 2) & 0xFFF:03X}")
