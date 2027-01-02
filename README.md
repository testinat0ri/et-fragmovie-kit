# ET fragmovie kit

Make an Enemy Territory: Legacy fragmovie from your own demos, with an AI coding agent (Claude Code) as your editor.
You answer questions about style, music, frags and freecams. The agent scans your demos, records the frags in a hidden game window, flies freecams that never clip through walls, and cuts everything on the beat.

Made while building the fragmovie "Testi - Bot tier". The kit is the reusable part; the cut of that movie sits in `examples/` as one worked example, not as a template to copy.

## What is in here

| Path | What |
|---|---|
| `SKILL.md` | The playbook the agent follows: interview, pipeline, rules that were learned the hard way |
| `kit/setup.py` | First step: finds the game, demos and tools, writes the config, tells which frag sources are open |
| `install.ps1` | Adds Python, ffmpeg and the Python modules when missing |
| `kit/selftest.py` | Two-minute proof that the whole chain works on this PC, before any long job |
| `kit/gibhub.py` | Frags without demos of your own: a player's highlights from gibhub.gg, match demo turned into that player's view |
| `kit/scan.py` | Reads every demo once (via ETL Frag Finder) into a cache of your kills and headshots |
| `kit/find.py` | Lists frag candidates from the cache: `--min-kills`, `--gap`, `--min-hs`, `--weapons` |
| `kit/record.py` | Records first person clips and freecam paths with a second, hidden game instance |
| `kit/entities.py` | Positions of players, rockets, grenades and bombs from a demo: raw material for freecams |
| `kit/names.py` | Looks up who really played each match on gibhub.gg, for the names in the kill feed |
| `kit/bspnav.py` | Reads the map; tells whether a camera position is inside a wall |
| `kit/flycams.py` | Ready-made cams: fly into the player's view, fly out of it, low ground view of a blast |
| `kit/killfeed.py` | Draws your kills as kill feed lines: weapon icon or the game's own kill text, names in their game colours |
| `kit/join.py` | Joins rendered segments without the picture drifting off the sound |
| `kit/rawreel.py` | Review reel of every recorded frag with kill feed and frag id, before any editing |
| `kit/near.py` | Distance and facing per kill: where a victim view or bullet time cam works |
| `kit/trickjumps.py` | Finds fast runs and trick jumps in your demos |
| `kit/unskin.py` | Switches off a skin pak (christmas snow and the like) while the demo keeps playing |
| `kit/musicmap.py` | Beat grid, bars, drops and quiet parts of a track |
| `kit/demoparse.py` | .dm_84 demo parser (Python port of the ET: Legacy network code) |
| `bin/` | `UDT_converter.exe`, `UDT_json.exe`: demo tools built from [Oksii/uberdemotools](https://github.com/Oksii/uberdemotools) (`tools/build_udt.bat` rebuilds them) |
| `cfg/fragmovie.cfg` | Clean high quality look for recording (no HUD, no voice chat) |
| `examples/testi_bot_tier/` | Planner and renderer of one finished movie. Paths are hardcoded; read it, do not run it |

## Requirements

- Windows and ET: Legacy
- An AI coding agent that runs commands on your own PC and can look at images:

| Agent | Works |
|---|---|
| Claude Code in the terminal, the desktop app, VS Code or JetBrains | yes |
| OpenAI Codex, local (reads `AGENTS.md`) | should work, not tested |
| Claude Code on the web, Codex cloud | no: they cannot reach your game |
| Plain Claude or ChatGPT chat | no: they cannot start the game or record |

- Disk: raw video is about 90 MB per second at 240 fps. Sixty frags is 100 GB or more.
- Frags: your own demos (`.dm_84`), or matches gibhub.gg kept a demo of
- Everything else (Python 3.12, ffmpeg, the Python modules) is added by `install.ps1` when missing
- Optional: ETL Frag Finder command line tool (`etl-frag-cli.exe`) for headshot counts from your own demos

No GitHub account and no git needed: "Code", "Download ZIP" on this page works too.

## Does it work on my PC?

```
powershell -ExecutionPolicy Bypass -File install.ps1     # installs what is missing, checks the tools
py -3.12 kit/setup.py <your nick>                        # in a new, empty project folder
py -3.12 kit/selftest.py                                 # reads a demo, records 2 seconds in a hidden game window, checks the picture
```
Every line is PASS or FAIL with what to do about it. The agent runs these for you; they are here so you can see what happens.

## Install

```
git clone <this repo> %USERPROFILE%\.claude\skills\fragmovie
```
Open Claude Code in an empty folder and say: "make me a fragmovie, my nick is <your nick>". The agent sets everything up, asks about style and music and shows you your frags.

Two sources of frags: your own demos on this PC, or the match demos gibhub.gg keeps of recent gathers and cups (no demos of your own needed).

## What to expect

- The agent asks first: pace, reference movies, screen look, music, which frags count, which freecams you like.
- You get a list of candidate frags and pick.
- Recording takes about real time times four; you can keep playing meanwhile.
- First result is a 30 second test clip. Then the full movie, then rounds of feedback. Plan on several rounds: taste is the hard part, not the tooling.

## Limits

- The planner (which shot goes on which beat) is written per movie by the agent; there is no one-button editor here.
- The agent cannot hear. Check the sound mix yourself.
- The game draws no airstrike plane, only the bombs.
- Demos from old server versions need the old mod pak to play.

## License

GPL-3.0. `bin/*.exe` are built from UberDemoTools (GPL, source linked above). `kit/demoparse.py` is a port of, and `kit/etlsrc/` is copied from, [ET: Legacy](https://www.etlegacy.com) (GPL-3.0).
