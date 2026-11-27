# WRENNA-OVERDRIVE

### Overview
**WRENNA-OVERDRIVE** is a PSX-style retro wireframe anti-gravity time-attack racer created with Pyxel (Retro Game Engine for Python).

Navigate through a closed Catmull-Rom spline track, manage your speed with boost mechanics, and complete 3 laps for the best record!

### Features
- **Retro 3D Visuals**: PS1-esque wireframe rendering with perspective projection and integer snapping.
- **Dynamic Speed Effects**: FOV changes according to velocity, accompanied by boost residual trail effects.
- **Audio Support**: Equipped with OGG BGM & Sound Effects (automatically falls back to Pyxel's sound synthesizer if audio assets are missing).

### Requirements
- Python 3.8+
- [Pyxel] 2.0+

### How to Run
1. Clone or download this repository.
```bash
git clone https://github.com/anselm1234-eng/wrenna_overdrive.git
cd WRENNA-OVERDRIVE
```

2. Install Pyxel via pip.
```bash
pip install pyxel
```

3. Run the game.
```bash
python wrenna-overdrive.py
```

### Controls
| Action | Keyboard | Gamepad |
| :--- | :--- | :--- |
| Steer Left / Right | `Left` `Right` / `A` `D` | D-Pad Left / Right |
| Boost | `Up` / `Z` / `Space` | `A` Button / `B` Button |
| Start (Title Screen) | `Z` / `Space` / `Enter` | `A` Button / `Start` Button |
| Reset (Return to Title) | `R` | `Start` Button |
| drift | `shift` / `x` |

### 💡 Course Customization (Hacking Point)
You can easily generate completely new track shapes by changing the random seed in the `build_track()` function (around line 115) inside `wrenna-overdrive.py`!
```python
# Change the seed value inside build_track()
rnd = random.Random(42)  # Change 11 to any integer to generate a new track!
```

### Credits
- **Developer / Game Design**: (https://github.com/anselm1234-eng)
- **Audio Assets (BGM / SFX)**: Generated with ElevenLabs

### License
This project is licensed under the [MIT License](LICENSE).
