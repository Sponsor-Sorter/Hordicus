# Hordicus v2.0.58 — Complete HD Playtest

A complete Windows x64 playtest with the current HD combat,regional dungeons and loading work. This is now the latest stable-channel download and also supports the Online Beta save profile. It remains a playtest,not a finished-game certification.

## Download and install

1. Download **[Hordicus-2.0.58-Setup.zip](https://github.com/Sponsor-Sorter/Hordicus/releases/download/v2.0.58/Hordicus-2.0.58-Setup.zip)**.
2. Extract the small setup ZIP and double-click **Install.cmd**.
3. Choose a parent folder with at least 15 GB free. Setup downloads,joins and verifies the complete game,then creates a new **Hordicus-2.0.58** folder.
4. Normal/stable players run **Hordicus.exe**. Existing Online Beta players run **Hordicus Online Beta.exe** to retain their separate progression. Both support solo and 2–4-player co-op.

The complete archive is 2.84 GB,so GitHub hosts it as three checked parts. The setup handles these automatically. Keep all installed runtime files. This is a **manual side-by-side installation**: older in-game updaters cannot accept the larger online-enabled package. Existing installations and prior public releases stay available.

Normal saves remain under `%LOCALAPPDATA%\Hordicus`; Online Beta saves remain under `%LOCALAPPDATA%\Hordicus Online Beta`. Setup does not move,import,reset or overwrite either save folder. Back up saves before testing; do not open newer saves in older game versions.

## Included

- All six bosses and all regular/elite monster families use the current HD animations.
- All nine regional dungeon entrances and dungeon routes are integrated.
- Projectile origins,travel,weapon swings and hit areas are aligned with the current artwork; boss skill areas retain their approved timing and damage rules.
- HUD,end-run and dungeon-loading repairs.
- Begin Run frame/buttons slide away together; loading shows the selected character,weapon,difficulty,cards,elapsed time and real preparation progress.
- Lossless prepared images and background CPU preparation reduce matched local run-loading tests from 58–65 seconds to 12–14 seconds. Warm-filesystem controlled tests; actual loading and performance vary.

Game source,editors,SDK headers,internal development documents,Blender masters,test profiles and developer controls are excluded. Runtime scripts and distributable online/audio components are included.

## Play with friends

Everyone uses **2.0.58**. Host via **Play → Co-op → Host Co-op** and privately share the party code. Friends use **Join Co-op**. Everyone chooses a character/weapon and the host begins. Duplicate characters are supported. Keep the host running; no host migration. No Steam/Epic launcher or password sign-in is required. Voice is optional and off by default; players handle network/microphone prompts themselves.

## Checks and limits

Both public executables are built with developer controls disabled. Runtime file hashes,archive CRCs,maps,original artwork and installer protections are checked. Earlier native tests cover the loading slide,cancellation/retry,all animation banks,all nine dungeon entry/return gates and co-op loading clocks. No full manual campaign,two-PC WAN/voice-quality or universal FPS acceptance is claimed.

Windows 10/11 x64 and an OpenGL-capable graphics driver are required. Report version,area,resolution,camera/zoom,party size and exact reproduction steps for bugs.
