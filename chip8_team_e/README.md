# Team E — CHIP-8 Retro Game Console

**Course:** COMP 3021 Computer Architecture (Fall 2026)  
**Instructor:** Dr. Mohammad Imtiyaz Gulbarga  
**Git Repository:** `[INSERT YOUR TEAM GIT REPO URL HERE]`

## Team E Members & Roles
- **Aidar Nasirov** — CPU (`fetch`, `decode`, `execute`, `8XYC` extra instruction, trace mode)
- **Alisher Dzhusuev** — Input/Output (`pygame` 640×320 display, white on dark blue `#0A192F`, keypad, timers, 440 Hz beep)
- **Aizhigit Zhigitekov** — Performance Analysis (instruction mix, CPI, 5-stage pipeline hazards, LRU cache simulator)

## Team E Variant Parameters
- **Extra Instruction (`8XYC`):** `VX = the bits of VY in reverse order`
- **Screen Colours:** White (`#FFFFFF`) on Dark Blue (`#0A192F`)
- **DXYN Cost per Row (Week 3):** `3 cycles` (`1 + 3 * N` total)
- **Cache Miss Penalty (Week 3):** `60 cycles`
- **Analysed Games:** Pong (`roms/pong.ch8`), Breakout (`roms/breakout.ch8`), Tetris (`roms/tetris.ch8`)

## Quick Start (Python + Pygame)
```bash
pip install pygame matplotlib numpy
python main.py roms/pong.ch8
```

### Additional Modes
- **Instruction Trace (Week 1 debugging):**
  ```bash
  python main.py tests/test_8xyc.ch8 --trace --headless --frames 5
  ```
- **Run Extra Instruction (`8XYC`) & CPU Unit Tests:**
  ```bash
  python -m unittest tests/test_cpu.py -v
  ```
- **Re-run Week 3 Performance & Cache Analysis:**
  ```bash
  python analysis/run_week3_analysis.py
  ```
- **Web Console (Bonus):** Open `web/index.html` in any modern browser and load any `.ch8` file from `roms/` or `tests/`.

## Controls
| Key | Action |
| :--- | :--- |
| `1 2 3 4` / `Q W E R` / `A S D F` / `Z X C V` | CHIP-8 Hex Keypad (`0`–`F`) |
| `P` | Pause / Resume |
| `N` | Step one instruction (while paused) |
| `Backspace` or `Shift + R` | Reset ROM |
| `T` | Toggle live CPU trace |
| `Esc` | Quit |
