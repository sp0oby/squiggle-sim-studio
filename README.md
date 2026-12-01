# Squiggle Sim Studio

The AI studio behind [Squiggle Sim](https://www.youtube.com/@SquiggleSim): one doodle "What if...?" Short a day, made, checked and posted by a team of Claude agents.

- **engine/**: the free doodle renderer (PIL), Kokoro voice, synthesized music and sound effects, loudness mixing
- **studio_team.py**: the agent crew (showrunner, scout, writer, fact checker, director, critic, packager, community, analyst)
- **studio_server.py + studio/studio.html**: the squiggly dashboard at http://127.0.0.1:8790
- **tools/**: QA checks, thumbnails, YouTube publishing and comments, channel art
- **docs/**: the Channel Bible, engine API, idea bank
- **episodes/**: each episode's script, scenes, package and thumbnail (videos and audio are rebuilt, not stored)

## Run it (Windows)

1. Copy `.env.example` to `.env` and put your Anthropic key in `.env`.
2. Double-click `What If Studio.bat`. The first run sets up Python, downloads the voice model and makes a desktop shortcut.
3. To post to YouTube, follow `docs/YouTube-Connect.md` (your OAuth file goes in `secrets/`, which is never committed).

Start with `00-START-HERE.md`.
