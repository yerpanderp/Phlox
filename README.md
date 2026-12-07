# Phlox

**A free Bee Swarm Simulator boost tracker for Windows.** Phlox reads your buff bar off the screen and shows live timers, stack counts and voice alerts in a clean overlay, so you never miss a Precision re-proc again.

Made by **YerpandDerp** and **Wynox**.

## Download

Get the newest `Phlox-V*.zip` from **[Releases](https://github.com/yerpanderp/Phlox/releases/latest)**, unzip it and run `Phlox.exe`.

- Keep `Phlox.exe` and the `_internal` folder together.
- No Python needed.
- Windows may show "Windows protected your PC" the first time, because Phlox isn't code-signed. Click **More info → Run anyway**.
- Updates install from inside the app: Home shows a new version when it's out.

## What it tracks

| | |
|---|---|
| **Timers** | Precision (read from the icon's fill, ~0.1s accurate, catches every re-proc), Super Smoothie, Pepper Boost, Inspire, Baby Love, Haste, Melody, Focus, Red Boost, Red / Pink Petal |
| **Stacks** | Precision, Precise Marks, Inspire, Haste, Focus, Red Boost, Dark Heat, and more |
| **Bear morphs** | Up to 3 at once, with a voice when one pops |
| **Abilities** | X-Flame and Scorching Star counters and cooldowns |
| **Lineup** | Tells you when your lineup is ready: "GO FOR SMILEY" |
| **Boosts** | Honey made, honey per minute, buff uptime and drops with an uptime graph, scorch pops, X-Flame lineups and scorch statistics for every boost, saved so you can compare |
| **Field corruption** | 1–100% from your buff bar |
| **X-Flame timer** | Counts down to the right moment to turn your flames into dark flames |

Phlox also has a hotbar macro, voice alerts with custom voice packs, three indicator styles, custom placement, presets and themes.

Phlox only **reads your screen**. It doesn't touch Roblox's memory, inject anything or send anything online, apart from checking GitHub for updates. It uses about 1–2% CPU.

## Building from source

You only need this if you're changing the code.

1. Clone the repo.
2. Run `BUILD EXE.bat`. It offers to install Python through winget if it's missing.
3. The build makes `Phlox.exe` + `_internal`, plus `release\Phlox-<version>.zip` to upload to a Release.

To run without building: `pip install -r requirements.txt`, then `python main.py`, or use `RUN (no exe).bat`.

**Code layout:**

| File | What it does |
|---|---|
| `main.py` | Menu, overlay, scanner thread, voice |
| `engine.py` | Detection and timers |
| `overlay_render.py` | Draws the indicators |
| `themes.py`, `decor.py` | Colours and theme decorations |
| `macro.py` | Hotbar macro |
| `updater.py` | GitHub update check and in-app install |
| `boost.py` | Boost tracking and history |
| `honey.py` | Reads the honey counter |

**Please don't hand-edit** `assets/templates`, `masks`, `abilities`, `glyphs`, `white`, `symbols` or `honey.npz`. Detection compares the screen against them.

## License

Phlox's code is licensed under the **GNU GPL v3** (see `LICENSE`). You can use, study, change and share it. If you share a changed version, it must also be GPL v3 with its source available.

**The name "Phlox" and the Phlox logo are not covered by the license.** Forks must use a different name and logo. See `NOTICE`.

## Credits

- **Bee Swarm Simulator** and its buff icons belong to **Onett**. Phlox isn't affiliated with Onett or Roblox. The icon crops in `assets/` are used only so the app can recognise buffs.
- **Fonts:** Poppins and Archivo Black, under the SIL Open Font License (`assets/fonts/OFL.txt`).
- **Icons:** Tabler Icons, MIT (`assets/ui/LICENSE-tabler-icons.txt`). The Discord and GitHub logos come from Simple Icons, CC0 (`assets/ui/LICENSE-simple-icons.txt`). Discord and GitHub are trademarks of their owners; Phlox isn't affiliated with them.
