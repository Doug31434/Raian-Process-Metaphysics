# Narration tools, Dec 10, 2026 (both models from one reading)

Doug read the whole MAP script once (19 min 20 s, no echo). No word-timed transcript was available, so:

- `dp.py`: splits the recording at its pauses and aligns the plain transcript's words to the speech chunks by dynamic programming (expected duration from word length, rewards for ending a chunk at punctuation).
- `items.py`: every on-screen line with its viewing time (TR, sampled from the pages with Playwright) and a tag: `M` = MAP only (Marian), `F` = Felt Tension model only, blank = both.
- `locate.py`: finds each line's first word in the transcript.
- `build.py`: cuts the two false starts in scene 9, builds two tracks (MAP: everything but the `F` line; the model: everything but the `M` lines and scenes 11-14), keeps natural pauses up to 3 s, and writes each page's `WARP` table, padding silence wherever a picture needs longer than the voice.

Outputs: `narr-main.mp3` (MAP) and `narr-ft.mp3` (Felt Tension model). The opening clips of MAP (`narr-title`, `narr-feast`, `narr-sources`) are unchanged from Dec 8. Paths inside the scripts point to the Dec 10 working folders.
