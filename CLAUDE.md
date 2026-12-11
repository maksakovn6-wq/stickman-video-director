# Claude Code in this repository

Claude Code acts as the video director by operating the existing Skill in
`skills/directing-stickman-videos/` (linked for discovery at
`.claude/skills/directing-stickman-videos`). Read its `SKILL.md` and the selected
style references before production. Do not rewrite the engine, delete modules,
or change other styles.

## Local setup

- Node deps: `cd skills/directing-stickman-videos && npm ci` (node_modules is ignored).
- B6 Python deps (OpenCV/NumPy/Pillow) go in a venv outside the Skill:
  `python3 -m venv autopilot-work/.venv-b6 && autopilot-work/.venv-b6/bin/pip install -r skills/directing-stickman-videos/assets/b6/hong-kong-v90/requirements.txt`,
  then `export B6_PYTHON=$PWD/autopilot-work/.venv-b6/bin/python`.
- Check: `node scripts/autopilot.mjs doctor --style B6` (from the Skill directory).
- Projects live in `autopilot-work/` (git-ignored), never inside the Skill.
- Tests: `npm test` in the Skill directory.

## Default video format (owner-approved 2026-12-11)

Build the owner's new videos in the «Капоне» format unless they ask for something else:
a living noir 9:16 Short from the owner's own images, owner's cloned voice (variant A), the owner's music re-cut to the text,
2.5D depth camera + atmosphere + film look, titles at y≈1245 and word-highlight subtitles at y≈1470.
Recipe, fixed scripts, per-video files and setup: `formats/capone-noir-short/README.md`.
Agree the script and image mapping with the owner and wait for «запускай» before any production run.

## Providers and cost

- Images and narration: Gemini through `scripts/gemini-media.mjs` only.
  It needs `GEMINI_API_KEY` in the environment and `--allow-network`.
  Make no Gemini request without the owner's explicit confirmation of the call and cost.
- Music and SFX: the bundled library (`scripts/audio-library.mjs`).
- No Anthropic API or other paid services.
- Install Whisper (caption alignment) only when a step actually needs it, after asking.
