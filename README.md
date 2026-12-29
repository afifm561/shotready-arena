# ShotReady Arena

A simulated film production handoff environment for Future AGI Hacks, Problem 06 (Open innovation), Track 05 (Best RL environment). It tests whether an agent can deliver the **current** brief with licensed assets, successful independent QA, and client approval where required. The environment is deliberately synthetic, not an actual video renderer or publishing tool. It is a new prototype made during the event.

Three difficulty levels: easy (basic handoff), medium (a render loses its audio track; client approval required), hard (a new client brief arrives during export, invalidating the render). Inputs vary by seed. Agent decisions are tool calls, not hard-coded answer strings. The evaluator owns the world state and event trace. A claimed success is not an accepted delivery.

Current policies are deterministic reference, no-op, premature-delivery shortcut, and a baseline that trusts render completion. They are **not LLMs**. External policies may call `Arena.observe()` and `Arena.step({"op": ..., "id": ...})`; observation copies cannot alter the simulator. Actions are `read_brief`, `select`, `render`, `qa`, `request_review`, `deliver`, `wait`. `deliver` takes the artifact ID; `select` takes an asset ID. Client review is simulated, never a real external message. There is no network or credentials required for the simulator.

Run: `python3 -m unittest -v`.

## Future AGI integration (verified locally)
With Python 3.12:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python benchmark.py
python evaluate_arena.py
python -m unittest -v
```
On Windows activate with `.venv\Scripts\activate`. The offline ALK 0.3.9 pull benchmark runs the actual policy against our reset/step environment; `benchmark.py` adds a process-local registry adapter and disables telemetry. It does not patch the SDK. The local exact-match evaluator independently evaluates the recorded world state and the externally computed gate conditions. Evidence is written to `artifacts/alk-pull-*.json` and `artifacts/evaluation.json`.

Initial sweep: ten seeds per level, 30 episodes per policy. Careful policy passed 30; each of three baselines passed 0. This is a controlled simulator result, **not** a claim about every possible agent or unseen judge test. New seeds can be tested with `python benchmark.py --seed 8373 --count 12` and `python evaluate_arena.py --start-seed 8373 --seeds 12`. The careful policy improves on the baseline by requiring independent QA and binding approval/delivery to the current version. The separately recorded action traces include evidence of rejected premature delivery and corrected missing-audio renders.

Team pips is registered for Future AGI Hacks. This repository contains the project, its benchmark evidence, and the demo. Contest submission is not yet confirmed.

## Interactive demonstration
Run `python server.py` from the repository root, then open `http://127.0.0.1:8091/`. Choose a policy, difficulty and any numeric seed. The server invokes the actual simulator for each new episode; the UI plays those generated state snapshots. Benchmark cards are explicitly labeled saved ALK evidence. HTTP endpoints and JavaScript syntax were verified. Browser visual/interaction verification remains pending (the renderer's local Chromium binary was unavailable).

Demo video: `demo/ShotReady_Arena_demo.mp4` (38 seconds). A captioned visualization produced directly from newly executed traces (not a browser screen recording or actual video rendering) plus the real native ALK benchmark report. Regenerate with `python -m pip install Pillow` and FFmpeg installed, then `python demo/render_demo.py` from the root; it saves to the platform temp directory in the current script. All test assets, client approvals and renders are synthetic.
