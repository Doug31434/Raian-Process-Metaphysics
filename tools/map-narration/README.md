# MAP narration tools (Dec 9, 2026)

Scripts that built the narrated Marian Archetype Presentation (`marian-archetype.html`) from Doug's recordings. They are kept here so a later session can re-time a new read-through without rebuilding the pipeline.

- `deecho3.py`: adaptive echo removal for a fixed-delay playback loop (the Dec 9 ScreenFlow read had one at 5.754 s). `deecho.py` is the first, fixed-gain version, kept for reference.
- `align.py`, `align2.py`: match Otter word times to the presentation's on-screen lines (difflib); output `anchors.json`.
- `build.py`: the edit list (source, start, end), silence compression and the source-to-edit time map (`edl.json`).
- `warp.py`: places each spoken line on its visual moment, pads silence where a picture needs longer than the voice, and writes the `WARP` table (`warp.json`) that the page uses.
- `podcast.py`: mixes the narration with the offline-rendered ambient soundtrack into one podcast file.

The paths inside the scripts point to the Dec 9 working folders (`/home/claude/audio`, `/home/claude/align`, `/home/claude/otter`); change them for a new run. A new read-through needs a new Otter transcript, new anchors and a new `WARP` table. Scene 1 (and the opening clips `narr-title.mp3`, `narr-feast.mp3`, `narr-sources.mp3`) came from the Dec 8 Zoom recording, which had no echo; scene 1's audio can be cut from the first ~36 s of the current `narr-main.mp3`.
