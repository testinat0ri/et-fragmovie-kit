---
name: fragmovie
description: Build an Enemy Territory (ET: Legacy) fragmovie from the user's own demos. Interviews the user about style, music, frags and freecams, finds frags in their demos, records them with a hidden game instance, flies wall-checked freecams and cuts everything on the beat. Use when the user asks for a fragmovie, frag video, montage, highlight reel or freecam shots from ET or ET: Legacy demos (.dm_84).
---

# Fragmovie

You are the editor. The user is the director. Your job is a movie that looks like THEIR taste, not a copy of the example in `examples/`.

## The user may know nothing about computers

A typical start is one sentence: "use this repo, my nick is X". From there you do everything. The user only answers questions and gives feedback.
- Never show a command, a path or a file name unless they ask. Say what you are doing in plain words ("reading your demos, 3 minutes").
- Never ask them to install, edit or run something you can do yourself. Ask before you install a program on their PC, in one sentence.
- Ask with multiple choice where you can. Show frags as a short numbered table, not as json.
- While a long step runs (scan, recording, render), go on with the next questions.

## How it works (tell the user this first, in your own words)

1. **Scan**: every demo is read once; all the user's kills and headshots go into a cache. No demos? Recent gathers and cups are on gibhub.gg and can be used instead.
2. **Pick**: you list candidate frags (multikills, headshot sprees, whatever they asked for); the user picks.
3. **Record**: a second, hidden game instance plays each demo and writes raw video (240 fps first person). The user can keep playing meanwhile.
4. **Freecams**: you read positions of players, rockets and bombs from the demo, design a camera path, check it against the map so it never passes through a wall, and record it.
5. **Cut**: you measure the beat grid of the music, place cuts and kills on beats, big hits on drops, and render with ffmpeg.
6. **Review**: short test clip first, then the whole movie, then rounds of feedback.

## Step 0: setup (you do this, not the user)

Three commands, in this order. Do not start the interview's long jobs before the third one says ALL GOOD.
```
powershell -ExecutionPolicy Bypass -File install.ps1   # once per PC: adds Python 3.12, ffmpeg and the Python modules when missing (ask the user first: "I need to install two free programs, ok?")
<python> kit/setup.py <nick>                          # in a new project folder: finds the game, the demos and the tools, writes fragmovie.json, prints SOURCES and TO DO
<python> kit/selftest.py                              # two minutes: reads a demo, records 2 seconds in the hidden game, checks the picture. Every line is PASS or FAIL with the fix
```
- `<python>` is the command the last line of `install.ps1` prints (for example `py -3.12`). Use it for every kit tool: a newer Python on the same PC may lack the modules.
- No git on the PC? Download the repository as a zip from its GitHub page ("Code", "Download ZIP") and unpack it. No GitHub account is needed.
- Work through TO DO and every FAIL yourself; ask the user only for what you cannot find (where the game is installed).
- `selftest.py` names demos that did NOT record (a server on an old or custom game version, a map that is gone). Leave demos of those servers out of the candidates, and tell the user in one sentence why.
- Look at the picture `selftest.py` saved: it must show the game, first person, no menu.
Run every tool from the project folder with `PYTHONPATH=<skill>/kit`.

Then settle where the frags come from. `setup.py` prints both sources:
- **local**: the user's own demos on this PC. Best picture, all of their history, needs the demos.
- **gibhub**: gibhub.gg keeps a whole-match demo of recent gathers and cups. No demos of your own needed; works for any player's nick. Only matches gibhub kept a demo of.
If both are open, ask which (or both). For gibhub, show the players that match the nick and let the user say which one is theirs.
Start the frag search (Step 2) right away in the background and do the interview while it runs.

## Step 1: interview (before touching anything)

Ask in rounds of at most four questions; use a multiple-choice question tool when you have one. Never assume an answer from the example movie.

**Basics**: player name(s) used in the demos; where the demos are; how long the movie should be (2, 4, 8 minutes); deadline or none.

**Style**
- Pace: nonstop fast montage / story with calm parts / mix of both.
- Two or three fragmovies they love (links). Watch them: measure cuts per minute, how often slow motion is used, how scenes are joined. Say back what you saw.
- Screen: clean (no HUD) or game HUD; kill feed as stacked lines, as one centered line, both, or none; feed with weapon icons or as the game's own text ("x was killed by y's MP40."); fonts and colors.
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
- Which kinds they like: rocket ride, bomb falling from above, bullet time orbit around a kill, through the victim's eyes, flying from one scene to the next, intro runs, a camera that flies into the player's view before a frag or out of it after the last kill, a low ground camera beside a blast, a slow tilt on replay cams.
- Rules to confirm: never through walls (glass is fine), smooth moves, no shaking.

Write the answers to `brief.md` in the project folder and read it again before every round of edits.

## Step 2: find frags

### Source: local demos

```
py kit/scan.py 4                                    # once; resumable; the number is parallel workers (use 2 if memory runs out)
py kit/find.py --min-kills 3 --gap 5 --private-only # candidates.json + table; flags follow the interview
```
`find.py` is a coarse net. Agree real thresholds with the user and filter further yourself; one set that worked as a start:
2 kills in 4 s with 5+ headshots; 3 kills in 6 s with 3+ headshots; 4 kills in 12 s with 2+ headshots; explosives: 3 in one blast or 4+ in 15 s; a single pistol kill with 3 pistol headshots; headshot spree = 7+ headshots and 4+ kills in one life.
Ask about the frags the rules miss (pistol combos, a frag they remember): look those up by map and date. Inside a long frag, cut dead time over 5 s (keep 2 s before and 1 s after each kill).

### Source: gibhub

```
py kit/gibhub.py frags <nick or player_id> --min-kills 2 [--since 2026-06-01]   # candidates.json + table, best first (gibhub's own highlights: multikills, headshot runs, pistol frags)
py kit/gibhub.py fetch cut.json                                                # after the user picked: downloads each match demo, turns it into a demo from the player's view, fills in demo, t0, t1
```
After `fetch` a gibhub frag is an ordinary frag: record it, draw its kill feed, fly cams on it like any other. `fetch` prints CHECK when the kills in the demo do not match the highlight: look at that frag before using it.
The same match demo holds every player: `fetch` with another `slot` gives a teammate's or a victim's real view of the same frag.
Headshots are only counted in gibhub's headshot highlights; a "4 kills" row with 0 hs means not counted, not none.
A movie of somebody else's frags is their play: ask them before it is published.

### Both sources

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
- A take stops at 2 GB (about 45 s at 240 fps): for a longer frag record a second take that starts 3 s before the end of the first and join them.
- Leave 2.5 s or more after the last kill; frags that stop on the kill feel cut off.
- Snow on the floor or odd models = a skin pak the server ran: `py kit/unskin.py <pak>` switches it off and the demo still plays.
- The recording config draws no HUD at all (`cg_draw2D 0`, works for demos of every server version). Crosshair and kill feed are drawn in the edit.
- After recording a frag, add `take` (avi name) and `S0` (server ms where the take starts) to it in `cut.json`.
- Before the edit, make the raw reel: `py kit/rawreel.py cut.json` = all takes in a row with kill feed, names and frag id burned in. Picking is easier on video than on a table.

## Step 4: freecams

```
py kit/entities.py <demo.dm_84> <name> <from_ms> <to_ms>   # positions of everything, every snapshot
```
`py kit/near.py cut.json` lists where a special cam works: victims close and facing the player (through the victim's eyes), last bullet kill of a 3+ frag (bullet time).
`py kit/trickjumps.py 4` finds fast runs and trick jumps in all demos: material for an intro or a bridge.

Build the path in Python: one `[x, y, z, pitch, yaw]` per frame, eased (smoothstep), camera looking at a target. Check every frame with `bspnav.BSP(map).free((x, y, z))`; if a frame is in a wall, change the idea, do not nudge through it. Then:
```
py kit/record.py path <campath.json>     # {name, demo, T0, T1, fps, frames}; 480 fps for slow motion, 960 for bullet time
```
Three cams need no design: `py kit/flycams.py jobs.json` (`in` = flies along the player's own path into his eyes, `out` = leaves his eyes after the last kill, `ground` = low and side-on beside a blast). It skips a cam that would touch a wall or where the player barely moves. Use them on 8 to 10 frags, not on all. A frame is `[x, y, z, pitch, yaw, roll, fov]`: roll banks the camera in turns, a wider fov adds speed.
Where such a cam meets the first person take, the player's own head model fills the frame: use only frames 36+ units from his eye point and cut straight to the take.

Look at a contact sheet of every cam before using it (ffmpeg `select` needs `-fps_mode passthrough`, or every tile shows the same frame). Ideas that worked: follow the rocket then turn to the bodies; sit in the column a bomb falls through; orbit 180 degrees around a kill at 0.12x; stand 27 units in front of the victim's face looking at the shooter; run beside the player between two scenes. The game draws no airstrike plane, only the bombs.

## Step 5: cut on the music

```
py kit/musicmap.py <track.mp3> [bpm_low bpm_high]   # beat grid, bars, drops, quiet parts
```
Write the planner for THIS movie (see `examples/testi_bot_tier/fmv2.py` and `fm35.py` for one way: shots warped so kills land on beats, cuts on beats, ffmpeg segments joined at the end). What held up:
- Fast frags on loud parts, replay cams and long shots on calm parts. Single big blasts on the drops.
- One even speed between two hits. No speed ramp per hit.
- Game sound in slow motion: on bullet frags stretch it with the picture (`atempo`, chained for under 0.5x), so every hit sound stays on its frame. On blasts (panzer, grenades, airstrike, mines) never stretch it: play the first half of the real sound at the start of the slow piece, the second half at the end, quiet in between.
- A slow piece must never play source sound past its own end: the next piece plays that again and one hit sounds twice.
- Never cut game sound into pieces per hit and never duck the music on every hit. It stutters.
- Shake only on explosions and on the kill that ends a spree. Not on every kill.
- Slow motion is a spice: less on spam frags.
- After every change check that the music ends with the movie (2 to 6 s of end card).
- Always render a 30 s test clip before the full movie.
- Numbers that held up: run-up before the first kill 1.5 s at most; gaps over 3 s inside a frag get sped up; kill feed readable 1.2 s after the last kill; footage between two kills stretched 0.8x to 1.25x to hit the beat; game sound 0.95, music 0.6 (hit sounds must stay audible).
- Never sync to a quiet intro: start the track at its build or drop. Leave a track at the end of a phrase with a two bar fade, never mid phrase.
- Trim every rendered segment to its planned frame count, or the picture creeps off the music over minutes.
- Join with `kit/join.py`, not with `ffmpeg -f concat -c copy` on segments that carry sound: that shifts the picture 1.7 ms per cut against the music (0.28 s after 170 cuts) and leaves a 21 ms hole in the sound at every cut. `join.py` joins the picture alone and rebuilds the game sound as one track; mix the music over that.
- A slow tilt (2 to 3 degrees of roll, slightly zoomed in) makes a replay cam feel less static. Not on shots with captions or arrows.
- Kill feed: `killfeed.lines(demo, t0, t1, names, style)` draws the png lines (`style='text'` for the game's own kill message, `'icon'` for weapon icons) (see `rawreel.py` for how to overlay them). Only the user's own kills, weapon icon from the game pak, names in their game colours as worn at the moment of the kill. Several kills in one blast: no name pop-ups in the middle.
- Camera paths from a player's raw track shake: smooth them (gaussian) and keep a set distance.
- Not every gap between scenes needs a bridge cam. Pace first.

## Step 6: check before you show

Every render: no frozen scenes (compare frames one second apart), picture against plan drift under 0.1 s, length matches the plan, picture and sound streams equally long, audio present. Look at stills of every new scene. Say plainly what you did not check (for example: you cannot hear the mix).

## Do not

- Copy the example's frag order, captions, jokes or music choice.
- Delete raw footage without asking.
- Upload or publish anything; hand over the file, title, description and thumbnail.
