---
name: fragmovie
description: Build an Enemy Territory (ET: Legacy) fragmovie from the user's own demos. Interviews the user about style, music, frags and freecams, finds frags in their demos, records them with a hidden game instance, flies wall-checked freecams and cuts everything on the beat. Use when the user asks for a fragmovie, frag video, montage, highlight reel or freecam shots from ET or ET: Legacy demos (.dm_84).
---

# Fragmovie

You are the editor. The user is the director. Your job is a movie that looks like THEIR taste, not a copy of the example in `examples/`.

## How it works (tell the user this first, in your own words)

1. **Scan**: every demo is read once; all the user's kills and headshots go into a cache.
2. **Pick**: you list candidate frags (multikills, headshot sprees, whatever they asked for); the user picks.
3. **Record**: a second, hidden game instance plays each demo and writes raw video (240 fps first person). The user can keep playing meanwhile.
4. **Freecams**: you read positions of players, rockets and bombs from the demo, design a camera path, check it against the map so it never passes through a wall, and record it.
5. **Cut**: you measure the beat grid of the music, place cuts and kills on beats, big hits on drops, and render with ffmpeg.
6. **Review**: short test clip first, then the whole movie, then rounds of feedback.

## Step 0: setup check

Needs Windows, ET: Legacy, ffmpeg + ffprobe on PATH, Python 3.12 with `librosa pillow numpy`, and the ETL Frag Finder command line tool (`etl-frag-cli.exe`).
Copy `fragmovie.example.json` to `fragmovie.json` in the user's project folder and fill in the paths. Run every tool from that folder with `PYTHONPATH=<skill>/kit`.

## Step 1: interview (before touching anything)

Ask in rounds of at most four questions; use a multiple-choice question tool when you have one. Never assume an answer from the example movie.

**Basics**: player name(s) used in the demos; where the demos are; how long the movie should be (2, 4, 8 minutes); deadline or none.

**Style**
- Pace: nonstop fast montage / story with calm parts / mix of both.
- Two or three fragmovies they love (links). Watch them: measure cuts per minute, how often slow motion is used, how scenes are joined. Say back what you saw.
- Screen: clean (no HUD) or game HUD; kill feed as stacked lines, as one centered line, both, or none; fonts and colors.
- Humor and captions: yes or no. Intro and outro: title card, runs through the map, cold open.
- Effects: none / light (shake on explosions, flash on cuts) / heavy (color shifts, letterbox, speed ramps).

**Music**
- Which tracks (files or links)? If none: which genre and mood; propose options, let them listen.
- One track or several with contrast (fast, calm, fast).
- Sync level: cuts on beats only / kills on beats too / big hits on the drops.
- Tell them: known tracks usually get a copyright claim on YouTube.

**Frags**
- What counts: multikills (from how many?), headshot sprees, pistol frags, rifle grenades and panzers, airstrikes, objective plays, trickjumps, funny moments.
- Competitive matches only, or public servers too. Which period.
- Frags they remember that must be in (map, opponents, roughly when).
- How opponents are named: as worn in that match. Never put a name on a kill from a player who was not in that match.

**Freecams**
- None / a few replays of the biggest frags / many.
- Which kinds they like: rocket ride, bomb falling from above, bullet time orbit around a kill, through the victim's eyes, flying from one scene to the next, intro runs.
- Rules to confirm: never through walls (glass is fine), smooth moves, no shaking.

Write the answers to `brief.md` in the project folder and read it again before every round of edits.

## Step 2: find frags

```
py kit/scan.py 6                     # once; resumable; about 0.13 s per demo
py kit/find.py --min-kills 3 --gap 5 # candidates.json + table; flags follow the interview
```
Show the table. The user's yes covers only the frags they name. Keep the cut in `cut.json` (same fields as candidates). Keep a `RECORDED.md` with what is recorded and what is not.

## Step 2b: names in the kill feed

```
py kit/names.py cut.json     # gathers: looks up each frag's match on gibhub.gg, pairs worn name with account nick -> names.json
```
- Default: the name and tag exactly as worn in that match.
- A joke or random name (a key bind, a smiley): replace it with the nick of the person who really played, and only if the lookup found them. Show the user every replacement.
- Opponent without a tag: ask the user which tag; everyone of one team gets the same tag.
- `?` in the table = not found (public server, old match). Leave as worn or ask. Never invent a name.

## Step 3: record

```
py kit/record.py pov <name> <YYYY-MM/demo-name> <start_ms> <seconds>   # start 3 s before the first kill, 7 s for airstrikes
```
- Recording runs in a hidden window. Only that instance is ever killed (`kit/kill_render.ps1`). Never kill `etl.exe` by name: the user may be playing.
- The first frame of every take is the limbo map: start shots a few ms after the take starts.
- An `ERROR:` in the result usually means a missing map or an older mod pak. Find the pak in the user's own folders or on the server the demo names. A mod pak carries game code: never take one from an unknown mirror.
- Footage is footage. Never re-record a take because the edit timing moved; fit it by speed.

## Step 4: freecams

```
py kit/entities.py <demo.dm_84> <name> <from_ms> <to_ms>   # positions of everything, every snapshot
```
Build the path in Python: one `[x, y, z, pitch, yaw]` per frame, eased (smoothstep), camera looking at a target. Check every frame with `bspnav.BSP(map).free((x, y, z))`; if a frame is in a wall, change the idea, do not nudge through it. Then:
```
py kit/record.py path <campath.json>     # {name, demo, T0, T1, fps, frames}; 480 fps for slow motion, 960 for bullet time
```
Look at a contact sheet of every cam before using it. Ideas that worked: follow the rocket then turn to the bodies; sit in the column a bomb falls through; orbit 180 degrees around a kill at 0.12x; stand 27 units in front of the victim's face looking at the shooter; run beside the player between two scenes. The game draws no airstrike plane, only the bombs.

## Step 5: cut on the music

```
py kit/musicmap.py <track.mp3> [bpm_low bpm_high]   # beat grid, bars, drops, quiet parts
```
Write the planner for THIS movie (see `examples/testi_bot_tier/fmv2.py` and `fm35.py` for one way: shots warped so kills land on beats, cuts on beats, ffmpeg segments joined at the end). What held up:
- Fast frags on loud parts, replay cams and long shots on calm parts. Single big blasts on the drops.
- One even speed between two hits. No speed ramp per hit.
- Never stretch game sound in slow motion; never duck the music on every hit. It stutters.
- Shake only on explosions and on the kill that ends a spree. Not on every kill.
- Slow motion is a spice: less on spam frags.
- After every change check that the music ends with the movie (2 to 6 s of end card).
- Always render a 30 s test clip before the full movie.

## Step 6: check before you show

Every render: no frozen scenes (compare frames one second apart), picture against plan drift under 0.1 s, length matches the plan, audio present. Look at stills of every new scene. Say plainly what you did not check (for example: you cannot hear the mix).

## Do not

- Copy the example's frag order, captions, jokes or music choice.
- Delete raw footage without asking.
- Upload or publish anything; hand over the file, title, description and thumbnail.
