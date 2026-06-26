# thebookui

A private, single-user, offline desktop **adult game suite** — a library of ~20 mini-games plus a handful
of casino games and tools (tasks, chastity, conditioning triggers, an optional toy seam), built around a
cast of invented characters. Local Flask app, SQLite, no network, no accounts.

## Run it

```bash
pip install flask
python run.py
# open http://127.0.0.1:5000
```

All runtime state lives in `data/` (gitignored) — delete that folder and nothing remains.

## Layout

- `src/f_services/games/` · `src/f_services/casino/` — the game engines (pure, deterministic, rng-injected).
- `src/f_services/conditioning/` — signals, tasks, triggers, the token/log substrate.
- `src/c_data/` · `src/a_interfaces/` — repositories + DB + the port protocols.
- `src/g_container/container.py` — the one wiring site.
- `src/ui/` — the Flask app (`web.py`) + templates + static.

## Cast & content

The characters are invented placeholder handles (`Nova / Lux / Sable / Vesper / Onyx / Wren / Indigo` and
the bulls `Rook / Drake / Cobra / Titan / Vex`) and the scenario copy is a starting skeleton — rename and
re-theme freely.

## Status

The standalone game / casino / tools screens are complete and runnable — a good base for UI design work.
The continuous "live session / director" ambient layer isn't included yet.
