PHLOX  V1.5
Made by: YerpandDerp and Wynox
=================================================

WHAT IT DOES
- Reads the buff bar at the top of your Roblox window (screen reading only,
  it never touches the game).
- Shows a click-through tile monitor on the right side of your screen.
  Each tile = buff picture, time left, drain bar, stack count.
  Tiles stay in the same spot every time, grey when the buff isn't up.
- Windows voice alerts (one after another, never overlapping):
    "precision"         at 20s left
    "red petal"         at 5s left
    "pepper boost"      at 30s left (Pepper x4 only)
    "smoothie"          at 30s left
    "precise marks"     every time it drops below x3
    "haste"             at 5s left (change it in the Indicators tab, 1-20s)
    "melody"            at 5s left (change it in the Indicators tab, 1-30s)
    "focus"             at 5s left (change it in the Indicators tab, 1-20s)
    "red boost"         at 5s left (change it in the Indicators tab, 1-15s)
    "<name> bear morph" every time a bear morph pops
  Every alert has its own Voice: ON/OFF button, plus a volume slider.
- F3 starts/stops tracking (changeable in Settings). Stopped = "PAUSED".

GETTING PHLOX
- Download the newest  Phlox-V*.zip  from
  https://github.com/yerpanderp/Phlox/releases/latest
- Unzip it anywhere (e.g. your Desktop) and double-click  Phlox.exe.
  Keep Phlox.exe and the "_internal" folder together. No Python needed.
- Windows may say it "protected your PC" the first time (Phlox isn't
  signed): click More info > Run anyway.

UPDATES
- Phlox checks GitHub for a new version when it opens (and every 6 hours).
  When one is out, Home shows it with an Install button: it downloads the
  new version, closes Phlox, swaps the files and opens the new one.
  Your settings and presets stay (they're kept in %APPDATA%).
- Settings > Updates: Check now, or turn the automatic check off.

BUILDING IT YOURSELF (only if you're changing the code)
1. Double-click  "BUILD EXE.bat". If Python isn't installed it offers to
   install it for you (Windows' own installer, winget) - then run it again.
2. It downloads what it needs and makes "Phlox.exe" + "_internal" in this
   folder, plus  release\Phlox-<version>.zip  (the file to upload to a
   GitHub Release, tagged with the version, e.g. V1.4).
   (Or skip the exe and use "RUN (no exe).bat".)

BOOST MACRO (Hotbar tab)
- Tick the hotbar slots to use and how often (seconds) each is pressed.
- F1 starts/stops it (change the key in Settings). It's separate from
  buff tracking (F3).
- Keys are only pressed while Roblox is the active window; it waits while
  you're in another app and carries on when you click back in. Turn on
  "Keep pressing when you leave Roblox" to have it press in any app.
- A small "MACRO ON" badge shows above the tiles (can be turned off).
- Slot ticks and intervals are remembered between launches.
- Coconut (Haste): turn on "Use coconut for Haste" and set which hotbar slot
  the coconut is in (7 by default). It drops a coconut:
    - when Haste isn't up (starts it at x1),
    - when Haste is at 6s or less (changeable), to refresh it,
    - and, with "Use coconut until x10 Haste" ticked, until you're at x10.
  At x10 it waits until Haste is low again. It presses the slot every 1s
  (changeable) while a coconut is needed - the game's own cooldown ignores the
  extra presses. Catching the coconut is up to you. It needs the macro (F1)
  running and tracking (F3) on with the Haste tile ticked. While it's on, that
  hotbar slot is left out of the normal slot list.

LINEUP DETECTOR (Lineup tab)
- Turn the whole detector on/off with the button at the top of the tab.
- Tick which buffs count (Precise Marks, Red Petal, Pink Petal, Baby Love,
  bear morphs, Inspire, Dark Heat, Haste, Melody) and set the minimums with
  the sliders. Haste and Melody start unticked.
  Precise Marks is ticked with a minimum of x2 by default; untick it or set
  it to x1-x3.
- When everything ticked is up, "GO FOR SMILEY" shows in the middle of the
  screen with how long the lineup stays valid (until the first counted buff
  runs out). The voice line and the banner can each be turned off.

USING IT
- Open Roblox (windowed is fine), then open Phlox.
- Home should say "Roblox found".
- Keep the menu window away from the top of Roblox - the buff bar has
  to be visible on screen to be read.
- Indicators tab: tick what you want on screen, speaker = voice on/off.
- Layout tab: Edit layout, monitor, position, size, opacity, style options.
- Indicators tab: how many bear morph indicators show (1-7).

MOVING THE INDICATORS (Layout tab > Edit layout)
- Every tile shows up over your screen. Drag any tile wherever you want it.
- Custom placement: scroll over a tile, or drag the red corner of the
  selected one, to make that tile bigger or smaller (40-150px). "Reset sizes"
  in Layout sets them all back to the Size slider.
- Shift + drag moves all of them together. Arrow keys nudge the last tile
  you touched by 1px (Shift + arrow = 10px).
- Column / Row / Grid line them all up (Grid uses the Columns slider).
  Reset puts them back where the automatic layout has them.
- Snap: on lines tiles up on a 10px grid; turn it off for pixel-exact moves.
- Done saves it (Enter), Cancel throws the changes away (Esc).
- "Automatic layout" goes back to the old grid on the right side. Your
  dragged positions are kept, so Edit layout brings them back.
- "Hide indicators" takes every tile off the screen (tracking and voice
  alerts keep working); "Show indicators" brings them back.

IF SOMETHING ISN'T DETECTED
- Buff missed:        raise Settings > Sensitivity a little (e.g. +0.05).
- Wrong buff shown:   lower it a little (e.g. -0.05).
- Different screen size / UI scale: icon size is found automatically;
  if it struggles set "Buff icon size" by hand (38px at 1920x1080).
- Timers are steady countdowns: they start when a buff pops, and restart when
  a new stack is picked up or the icon goes back to 100% (no dark shade).
  Bear morphs count down 30s from the moment they pop.
- If you open the app while a buff is already running, its timer starts as
  an estimate and becomes exact at the next refresh. (Bear morphs always
  count 30s from when the app first sees them.)
- A tile goes grey about 1 second after its icon leaves the bar.
- If Roblox is minimised, every timer keeps counting down. Precision
  re-checks itself against its icon when you come back, and also fixes
  itself during play if a refresh was missed.
- Counters: X-Flame (x/25) and Scorching Star (x/30) are read from the
  ability tokens at the bottom of the screen; after they pop the tile shows
  the cooldown (20s / 60s) instead. Dark Heat shows its stack count.
- Precise Marks flashes when it's under x3 (can be turned off in Overlay).
- The menu has its own title bar: drag it to move, - to minimise, X to close.
- Puffshroom and Scarlet Bloom are ignored on purpose.
- Scarlet Bloom petals (the darker red leaf) are ignored on purpose.
- Low-end PC? Settings > "Scans per second" sets how often the buff bar is
  read. 6-8 is still accurate and uses less CPU; 10 is the default.
  Unticking X-Flame and Scorching Star also skips reading the bottom of
  the screen.

NEW IN V1.5
- Boosts tab: press Start boost (or your Start / end boost hotkey) before you
  go, End boost when you're done. You get honey made (read off the honey
  counter at the top of Roblox, up to 999.99Q), honey per minute, uptime and
  times dropped for every tracked buff (click a buff), scorch pops, average
  time between scorch pops and X-Flame lineups (X-Flame and scorch within 5s).
  Pause / Resume, and it only counts while Roblox is in front. Every boost is
  saved: click one to see it, sort by newest / most honey / honey per minute,
  delete one with the x or clear them all.
- Uptime graph: click "Uptime graph" on a boost for a full timeline of every
  tracked buff (timer line with drops, uptime, average timer left, refresh
  margin, longest gap, drops list, and what every buff was at any moment).
- Scorching Star tile lights up and counts the 45s of scorch, then the last
  15s until it can charge again.
- Pink Petal: checks the colour so purple / periwinkle petals don't count.
  Voice: On pickup ("pink petal"), Running out ("pink petal low") or Both.
- Scorch statistics: the scorch card also shows "2nd X-Flame (avg left)", how
  much scorch was left when your second X-Flame popped (about 15s is ideal).
  Open the "Scorch statistics" dropdown under it to see every scorch: a 45s
  bar with your lineup X-Flame and 2nd X-Flame marked, and the time left.
  Only scorches where X-Flame was lined up count. Works on old boosts too.
- Fixed Precision sometimes dropping to ~10s and saying "precision" when the
  background behind the icon changed colour.
- Fixed X-Flame / Scorching Star counts sometimes showing the wrong number.
- Field corruption tile: shows 1-100% from your buff bar, says
  "field corruption" once when it shows up.
- X-Flame dark flames timer: after X-Flame pops, "Dark flames in: x.xs" shows
  under the X-Flame tile, then "Dark flames now!" (Indicators > X-Flame timer).
  It always warns a set time before the X-Flame flames vanish (default 2.5s).
  X-Flame flames start about 0.45s after the pop and last 4s, x1.25 with
  Gifted Spicy Bee (switch) and x1.5 while Flame Fuel is in your buff bar
  (Phlox reads Flame Fuel by itself, it doesn't get its own indicator).
- Indicators turn orange-red when they hit their warn time (Layout > Style,
  "Turn red at warn time").
- Indicators tab: every icon in the same frame, clearer "Warn __ left", the
  warn box greys out when that buff's voice is muted, and a hint for dragging
  buffs into a new order. New on / off switches with a smoother slide.
- Lineup: the badges stay grey until Phlox is reading Roblox.
- Rounder look: every buff icon (Lineup, Boosts, Hotbar, Uptime graph) sits in
  the same rounded frame, and the Uptime graph panels, timeframe buttons,
  number boxes, Hotbar slot numbers (now centred), layout toolbar and tour
  card have rounded corners.
- Voice settings moved to Settings > Voice: pitch, speed, volume, Test voice.
  Voice packs: make a folder in your voices folder with .wav / .mp3 files
  named after each line (Open voices folder has a how-to). Missing lines use
  the robot voice.
- Hotkeys: the report key (F4) can be changed or cleared, and there's a new
  Start / end boost key (no default).
- Settings and boosts are now kept in %APPDATA%\Phlox (your old settings are
  copied over by themselves).
- Fixed Baby Love sticking at 0.0s while it was still up, and it now catches
  every refresh (also at 720p and when the screen goes dark).
- Fixed Haste and Melody running down to 0 while the buff was still up, and
  "x10" no longer reads as "x1" for a moment.
- Fixed the Scorching Star / X-Flame indicator freezing on an old number when
  the ability was on cooldown.
- Adaptive scanning is now a beta setting and off by default (Settings >
  Detection). When it's on, it stays at full speed during a boost and while
  X-Flame / Scorching Star are charging.
- Phlox remembers where X-Flame and Scorching Star are on your hotbar between
  launches, so they show up right away.
- The Phlox window can be resized, the title bar matches your theme, tabs
  switch instantly and the mouse wheel scrolls smoothly.
- The Uptime graph window fits your screen and its panels can't squash.
- Home has Discord and GitHub buttons. Your ticked buffs are remembered.

NEW IN V1.4.2
- Works with Windows HDR: if the buff icons look washed out or too dark to
  Phlox, it corrects the colours by itself.
- Fixed the in-app updater not installing updates.
- Fixed Haste going blank for a while when other buffs pushed it along the bar.
- Scorching Star pop detection (says "scorch"). Lineup and Hotbar both have
  an "Only during scorch" option: smiley alerts / key presses only for the
  45s after it pops.
- New hotkey to show / hide your indicators (Settings > Hotkeys, no default).
- Tidier menus: all screen and detection settings are in Settings >
  Detection, indicator style is on Layout, Coconut for Haste is on Hotbar.

NEW IN V1.4.1
- Tiles snap together: turn an indicator off and the rest close the gap
  (Custom layout too). New "Tidy up" button on the Layout tab and in Edit
  layout snaps everything back into a neat grid.
- Indicator size now goes down to 20px.
- Adaptive scanning (Settings > Detection, on by default): scans slower
  when nothing is changing, full speed when a buff is running low.
- Loading a preset puts your tiles straight back where that preset had
  them.
- Quick tour the first time Phlox opens (skippable, replay it from
  Settings).
- Fewer false "melody" / "baby love" calls: a buff has to look low for a
  moment before Phlox says it.
- Fixed tiles staying grey even though your buffs are on screen: Phlox
  could lock onto the wrong spot for the buff bar and never look again.
  Now it re-checks and fixes itself within a few seconds.
- "Can't see your buff icons" now tells you if Phlox only sees a black
  screen (fullscreen Roblox).
- Fixed a small dark box showing on the Lineup tab while typing.

NEW IN V1.4
- New menu: Phlox logo, side tabs (Home | Indicators, Lineup | Layout |
  Hotbar, Misc | Settings), pin button (keep the menu on top), Track and
  Macro status dots. The menu remembers where you left it, and
  pops up in front when Phlox opens.
- Home: Start tracking (F3), Start macro (F1), Hide / Show indicators, and a
  box that tells you what isn't working (Roblox not found or minimised,
  buff icons not visible, menu covering Roblox, Coconut on with Haste
  unticked, a hotkey taken by another app, indicators hidden).
- Indicators: voice on/off, volume and a Test button; Indicator style
  (Classic, Ring, Square ring); one row per buff with a tick, the speaker
  (mute that buff's voice) and "Warn __ left". Every timed buff can warn now
  (Inspire, Baby Love and Pink Petal start muted). Bear morphs: 1-7
  indicators and one speaker for all morph voices.
- Updates: Phlox finds new versions on GitHub and installs them from Home.
- Every slider: click its number to type an exact value (e.g. 1250px, 85%).
- Precise Marks: choose when it warns - under x1, x2 or x3 (Indicators tab).
- Layouts saved with 7 bear morph indicators start over from the automatic
  positions (they had gaps where morphs 4-7 used to be).
- Minimise / restore: fades out without sliding, and comes back all at once.
- Bear morph indicators: 1-3 again (was 1-7).
- Voice alerts are quiet while you're in another app (Phlox's own menu still
  talks). Indicators > "Talk when I tab out" turns that back on.
- Lineup is back, in the new menu style: "Watch my lineup" switch, live
  Ready / Not ready with a progress bar and what's missing, one row per
  buff it needs (with its minimum and a live chip), Must include Mother
  Bear, and the GO FOR SMILEY banner / voice with a Preview button.
- Layout: Placement Auto / Custom, Edit layout, Snap to grid, Hide indicators
  when you leave Roblox (on by default), Monitor, per-row / position sliders
  (Auto only - greyed out with Custom), each indicator its own size (Custom),
  Size, Opacity, Show buff names,
  Show timer text, Grey out when inactive (off = hide buffs that aren't up),
  Flash Precise Marks, Show credit.
- Hotbar: slots 1-7. The Coconut slot is locked while Coconut for Haste is on.
- Misc: Coconut for Haste (moved from the Macro tab).
- Smooth rounded window corners and rounded cards on every Windows version,
  plus new icons (sidebar, title bar, Home buttons, speakers).
- The menu has one fixed size; it fades in when it opens or comes back, and
  fades out when minimised or closed.
- Settings: Theme (Red, Blue, Green, Purple, Orange, Yellow, Black, White,
  Gray - the indicators follow it too), both hotkeys (warns if the key is
  already used by Phlox, is a hotbar key 1-7, or another app has it), scans
  per second (max 15), sensitivity, presets (Preset 1, add more, rename,
  load / save).
- Tracking starts by itself when Phlox opens (F3 still pauses / resumes it).
  While another window covers the top of Roblox the timers keep counting and
  nothing is read.
- Indicators: drag the grip on a buff row to change the order the indicators
  show in. Field Boost is now Pepper Boost (new icon). Detection card at the
  bottom: Read buffs from Roblox / Monitor, Monitor resolution.
- Hotbar: "Keep pressing when you leave Roblox" (off by default). Careful:
  with it on, 1-7 also get typed into chat, Discord or any app you click into.
- Removed: buff-length settings, debug view, Preview indicators,
  Settings > General.
- F4 still saves a report (not on the menu): pictures of the buff bar and the
  ability tokens + what Phlox saw, into the "reports" folder next to the app.
  Press it the moment something looks wrong and send the files.

NEW IN V1.3 TEST 3
- Focus and Red Boost are also recognised by their picture's outline at any
  drain level (test 1 only knew them from a video and missed real Focus).
- Focus tile (green eye): 20s timer + x1-x10 stacks, timed from the icon's
  draining background, catches every refresh (also at x10). Voice "focus".
- Red Boost tile: 15s timer + x1-x10 stacks, same timing. Blue Boost (same
  picture in blue) is ignored. Voice "red boost". Neither is in the Lineup.
- Fix: a Precision re-proc could be missed when the see-through (drained) part
  of the icon looked filled; the timer then ran to 0 while Precision was up.
  Phlox now trusts a steady icon over the timer within about a second.
- Fix: a Brown Bear morph tile could appear from bear-coloured scenery next to
  the bar (trees, walls) and stay for 30s.
- Minimising and restoring the menu: it's minimised as it is (it used to be
  rebuilt), and stays invisible on restore until it has fully repainted, then
  appears in one go.
- Overlay tab: "Reset position" now also moves every slider back, and
  "Distance from right edge" goes up to 4000px (big / 4K monitors).
- Less memory: tile pictures, slider shapes and the event log no longer pile
  up over a long session.
- About half the CPU for reading the bar: the bar's position is re-checked
  every 2s once it's locked on (was 0.5s), only the bar's own rows are
  captured in between, buffs Phlox doesn't track are re-checked less often,
  stack numbers are only re-read when they change, and recognition does far
  less maths per icon. The tiles overlay is put together at screen size, so
  a changing timer only redraws its own tile.
- Faster start: BUILD EXE.bat now makes a one-folder app (Phlox.exe + an
  "_internal" folder) that opens in about a second instead of unpacking
  itself every launch. Keep the two together.
- Coconut for Haste in the Macro tab (see BOOST MACRO).
- Haste tile: x1-x10 stacks, 20s timer that restarts on every new stack and
  every refresh (also at x10). Coconut Haste (same picture, ~2s) is ignored.
- Melody tile: 30s timer, restarts on every refresh.
- Both sit just before the petals, have a voice line with an adjustable
  "say it at __ seconds left", a duration in Settings, and a Lineup toggle
  (Haste also has a minimum-stack slider).
- Edit layout: drag every tile anywhere on the screen (see MOVING THE TILES).
- Hide indicators / Show indicators button.
- Bear morph tiles: choose 1-3 in the Overlay tab. An empty morph tile now
  shows a grey Black Bear.
- New pictures for Precision, Precise Marks, Baby Love, Melody, Haste and all
  six bear morphs.
- Fix: the buff bar position no longer jumps for a second when something
  flashes over it. That jump used to grey every tile briefly and could show a
  bear morph or drop Precision that wasn't really gone.

NEW IN V1.3
- Precision timer reads the purple fill line row by row: accurate to ~0.1s and
  catches every re-proc, even at x10.
- Super Smoothie and Pepper Boost are timed the same way (their coloured fill
  drains one row every ~32s / ~24s). No more fake restarts every ~3.5 minutes,
  and after tabbing back in the timer snaps back to the icon within one row.
- X-Flame / Scorching Star: the cooldown no longer flickers back to "0" while
  the faded token is still cooling down, and no fake second cooldown right
  after one ends.
- White petals are no longer counted as Pink Petal.
- Lineup: Precise Marks can be unticked, and its minimum is a slider (x1-x3).
- F6 records every buff icon + ability token (lossless) for debugging.
- "RUN (no exe).bat" stays open and shows the error if Phlox crashes.
- New menu design (works with every theme): slim title bar with a version tag,
  a live "Tracking" pill, small status chips (Roblox found, macro, hotkey),
  underline tabs, settings-style groups with small headings, on/off switches
  on the right of every row, slim sliders, quieter dropdowns. The Lineup tab
  shows Ready / Not ready with a progress bar and a status chip per buff.
- Switches, slider knobs, buttons and the scrollbar are drawn smoothed, so
  they are properly round instead of blocky.
- 10 new themes: Halloween, Spring Bloom, Summer Beach, Winter Frost, Pepper
  Patch, Sunflower Field, Mountain Top, Royal Jelly, Midnight Galaxy and
  Forged Ember (each with its own decorations).

NEW IN V1.2
- Much lower CPU use: icons that haven't changed aren't re-recognised every
  scan, recognition runs on all icons at once, the ability-token search is
  cheaper and backs off when the tokens aren't on screen, and the overlay is
  only redrawn when something on it actually changes. Detection results are
  the same as V1.1.

Settings (hotkey, voice, layout) and boosts are saved in %APPDATA%\Phlox.
Buff ticks reset to all-on every launch.
Fonts: Archivo Black and Poppins (SIL Open Font License). Icons: Tabler Icons (MIT, assets/ui).
Discord and GitHub logos: Simple Icons (CC0, assets/ui/LICENSE-simple-icons.txt). Discord and GitHub
are trademarks of their owners; Phlox isn't affiliated with them.
