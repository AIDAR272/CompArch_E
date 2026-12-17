"""Builds Team E's Extra Instruction (8XYC) test program in .ch8 and .hex formats.

Extra instruction: 8XYC -> VX = the bits of VY in reverse order.
This program:
  1. Tests 3 byte patterns:
     - 0xB3 (10110011) -> 0xCD (11001101)
     - 0x0F (00001111) -> 0xF0 (11110000)
     - 0xA2 (10100010) -> 0x45 (01000101)
  2. Stores each input & reversed byte in memory and draws them as 8x1 sprites
     so the bit-reversal is visually verifiable on the 64x32 display.
  3. Compares each reversed result against the expected constant; if all 3
     match, draws 'P' (Pass, hex 0xC? No, draws font 'F' or a checkmark sprite)
     at (48, 6); otherwise draws an 'X' sprite.
"""

from pathlib import Path


def build_test_8xyc() -> list[int]:
    # Memory layout:
    # 0x200..: instructions
    # 0x280..: 1-byte sprite buffer (written via FX55) and checkmark / X sprites
    buf_addr = 0x280
    pass_sprite_addr = 0x290
    fail_sprite_addr = 0x298

    words: list[int] = [
        0x00E0,  # 0x200: Clear screen
        0x6E00,  # 0x202: VE = 0 (error counter)

        # --- Test 1: 0xB3 -> 0xCD ---
        0x61B3,  # 0x204: V1 = 0xB3
        0x821C,  # 0x206: V2 = reverse_bits(V1) -> should be 0xCD
        0x60B3,  # 0x208: V0 = V1 (0xB3)
        0xA280,  # 0x20A: I = 0x280
        0xF055,  # 0x20C: mem[I] = V0
        0x6308,  # 0x20E: V3 = x = 8
        0x6406,  # 0x210: V4 = y = 6
        0xD341,  # 0x212: draw 8x1 sprite of input 0xB3 at (8, 6)
        0x6000,  # 0x214: V0 = 0
        0x8020,  # 0x216: V0 = V2 (reversed)
        0xF055,  # 0x218: mem[I] = V0
        0x6318,  # 0x21A: V3 = x = 24
        0xD341,  # 0x21C: draw 8x1 sprite of reversed 0xCD at (24, 6)
        0x32CD,  # 0x21E: skip if V2 == 0xCD
        0x7E01,  # 0x220: VE += 1 (fail)

        # --- Test 2: 0x0F -> 0xF0 ---
        0x610F,  # 0x222: V1 = 0x0F
        0x821C,  # 0x224: V2 = reverse_bits(V1) -> should be 0xF0
        0x600F,  # 0x226: V0 = 0x0F
        0xF055,  # 0x228: mem[I] = V0
        0x6308,  # 0x22A: V3 = x = 8
        0x640B,  # 0x22C: V4 = y = 11
        0xD341,  # 0x22E: draw input 0x0F at (8, 11)
        0x8020,  # 0x230: V0 = V2
        0xF055,  # 0x232: mem[I] = V0
        0x6318,  # 0x234: V3 = x = 24
        0xD341,  # 0x236: draw reversed 0xF0 at (24, 11)
        0x32F0,  # 0x238: skip if V2 == 0xF0
        0x7E01,  # 0x23A: VE += 1

        # --- Test 3: 0xA2 -> 0x45 ---
        0x61A2,  # 0x23C: V1 = 0xA2
        0x821C,  # 0x23E: V2 = reverse_bits(V1) -> should be 0x45
        0x60A2,  # 0x240: V0 = 0xA2
        0xF055,  # 0x242: mem[I] = V0
        0x6308,  # 0x244: V3 = x = 8
        0x6410,  # 0x246: V4 = y = 16
        0xD341,  # 0x248: draw input 0xA2 at (8, 16)
        0x8020,  # 0x24A: V0 = V2
        0xF055,  # 0x24C: mem[I] = V0
        0x6318,  # 0x24E: V3 = x = 24
        0xD341,  # 0x250: draw reversed 0x45 at (24, 16)
        0x3245,  # 0x252: skip if V2 == 0x45
        0x7E01,  # 0x254: VE += 1

        # --- Draw Pass (checkmark) or Fail (X) ---
        0x632E,  # 0x256: V3 = x = 46
        0x6409,  # 0x258: V4 = y = 9
        0x3E00,  # 0x25A: skip if VE == 0
        0x1262,  # 0x25C: jump to fail draw (0x262)
        0xA290,  # 0x25E: I = pass_sprite_addr
        0x1264,  # 0x260: jump to draw (0x264)
        0xA298,  # 0x262: I = fail_sprite_addr
        0xD345,  # 0x264: draw 8x5 status sprite at (46, 9)
        0x1266,  # 0x266: infinite loop at 0x266
    ]

    rom = bytearray(0x2A0 - 0x200)
    for idx, w in enumerate(words):
        rom[idx * 2] = (w >> 8) & 0xFF
        rom[idx * 2 + 1] = w & 0xFF

    # Checkmark 8x5 sprite at 0x290 (offset 0x90)
    pass_sprite = [0x02, 0x04, 0x88, 0x50, 0x20]
    for i, b in enumerate(pass_sprite):
        rom[pass_sprite_addr - 0x200 + i] = b

    # X 8x5 sprite at 0x298 (offset 0x98)
    fail_sprite = [0x88, 0x50, 0x20, 0x50, 0x88]
    for i, b in enumerate(fail_sprite):
        rom[fail_sprite_addr - 0x200 + i] = b

    return list(rom)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    rom_bytes = bytes(build_test_8xyc())

    ch8_path = out_dir / "test_8xyc.ch8"
    ch8_path.write_bytes(rom_bytes)

    hex_lines = []
    for i in range(0, len(rom_bytes), 2):
        addr = 0x200 + i
        word = (rom_bytes[i] << 8) | rom_bytes[i + 1]
        hex_lines.append(f"{addr:03X}: {word:04X}")
    hex_path = out_dir / "test_8xyc.hex"
    hex_path.write_text("\n".join(hex_lines) + "\n", encoding="utf-8")
    print(f"Wrote {ch8_path} ({len(rom_bytes)} bytes) and {hex_path}")


if __name__ == "__main__":
    main()
