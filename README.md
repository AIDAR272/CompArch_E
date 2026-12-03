# CHIP-8 Console (COMP 3021 Final Project)
## TEAM E
```
TEAM MEMBERS :AIDAR ALISHER AIZHIGIT
INSTUCTOR : Mohammad Imtiyaz Gulbarga
```


## Run
```
pip install -r requirements.txt
python main.py games/pong.ch8
python main.py games/pong.ch8 --ipf 12      # instructions per frame (default 11)
python main.py games/pong.ch8 --trace       # print PC, opcode, registers
```

## Controls
| CHIP-8 | Keyboard |
|---|---|
| 1 2 3 C | 1 2 3 4 |
| 4 5 6 D | Q W E R |
| 7 8 9 E | A S D F |
| A 0 B F | Z X C V |

F1 pause/resume, F2 step one instruction (when paused), F3 reset, Esc quit.

## Files
- `chip8.py` - the machine: memory, registers, stack, timers, display, fetch/decode/execute.
- `main.py` - window (10x10 pixels), 60 FPS loop, keypad, beep, pause/step/reset.

## Design notes
- 60 frames/s, ~11 instructions per frame; both timers drop once per frame.
- DXYN: XOR drawing, VF = 1 on erase, start position wraps, pixels past the edge are cut off, one draw per frame (display wait).
- 8XY1/2/3 reset VF, 8XY6/E shift VY, FX55/FX65 increase I, as in the handout/COSMAC.
- FX0A waits for a key press and release.
