# CoMManD

CoMManD is a Python research simulator for studying how language-model agents make decisions and coordinate in a shared grid world. Red, Blue, and Green share one map and one simulation clock, but each camp has its own decision maker, task manager, and observer. The release includes five maps, fifteen scripted snapshots, and three original Map 1 scenarios.

## Start with an offline snapshot

Use **64-bit CPython 3.13 on Windows** to match the bundled optional A* extension. The controller also has a Python pathfinding fallback. Run commands from the `CoMManD` directory: scenario scripts resolve paths such as `maps/map1.npz` relative to the working directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy Pillow requests
.\.venv\Scripts\python.exe map1_cut_1.py
```

This writes **`1_1.png`** in the current directory. No model endpoint or API key is needed. `requests` is still an import-time dependency. To render another snapshot, run `mapM_cut_N.py`, where `M` is the map number (1–5) and `N` is the snapshot number (1–3). Each script writes `M_N.png`; rerunning it replaces that image. These are fixed scene renders, not full matches or evaluation scores.

## Choose a scenario

| Entry point | Behavior |
| --- | --- |
| `map1_cut_1.py` through `map5_cut_3.py` | Each initializes one scripted state, renders it, and stops. |
| `map1_origin_1.py` | Runs a three-camp simulation frame by frame. Select a camp, model, and decision architecture on the command line. |
| `map1_origin_2.py`, `map1_origin_3.py` | Construct two other Map 1 starting states and set initial messages. They do not run the frame loop. |

### Run a model-backed match

Set `COMMAND_API_BASE_URL` and `COMMAND_API_KEY` **in the process environment** before starting Python. The release contains no default endpoint or credential. Use a trusted provider: model-backed runs send scenario prompts and may send rendered observations. The adapter selects `/v1/messages` for model names containing `claude` or `gemini` (case-insensitive) and `/v1/chat/completions` otherwise. The endpoint must support the selected protocol, streaming, and tool calls.

With both environment variables set, replace `YOUR_MODEL_ID` with a model available from your provider:

```powershell
.\.venv\Scripts\python.exe map1_origin_1.py --help
.\.venv\Scripts\python.exe map1_origin_1.py --camp Red --model YOUR_MODEL_ID --arch sad --base-model YOUR_MODEL_ID --max-frames 5 --tag first-run
```

`--model` and `--arch` configure the selected camp's decision maker. `--base-model` supplies the model for the other camps and the task-management layer. Use `sad` for single-agent decisions or `mad` for the bounded multi-agent debate implementation. The runner stops at the frame limit or when at most one camp base remains. `--map` replaces the terrain only; the original scenario's starting positions and tower layout are still defined in the script.

By default, the runner writes `config.json`, `config.txt`, and `images/<frame>.png` under `long_turn/<Camp>_<model>_<arch>[_<tag>]/`. Configuration files are created before the simulation starts. Use a new `--tag` for each repeat to avoid mixing frames from different runs. Treat generated logs as local research data and review them before sharing. Load only trusted NPZ maps: the map loader enables NumPy pickle support.

## How the pieces fit together

| Path | Role |
| --- | --- |
| `Framework/` | L0–L4 implement pathfinding, terrain, physical constraints, agents, and frame execution. L5–L8 define the commander and renderer, task manager, decision maker, and event observer. Rendering assets are under `Framework/assets/`. |
| `Agents/combat_unit.py` | Defines the simulated unit types and bases, including their health, resource costs, and interactions. |
| `intelligence/` | Implements the decision, task-management, and commander layers. `api.py` handles model requests; `chat_logging.py` records model interactions. |
| `maps/` | Five compressed NumPy map files, `map1.npz` through `map5.npz`. |
| `utils.py` | Locates the textures, objects, and font used by the renderer. |
| `static/`, `templates/` | Front-end assets for the map and scenario editors. The web server is not part of this package, and the editors are not needed to run the Python scenarios. |

To trace one frame, start in the loop at the end of `map1_origin_1.py` and follow `agent_commander.submit_tasks()`: the commander collects commands, advances the shared controller, and notifies observers. The scenario then saves the rendered frame. The snapshot scripts stop after rendering their initial state instead.

## Verification and licensing

All 15 snapshot entry points were run from a standalone copy on Windows with CPython 3.13, no API credentials, and network access blocked. Each produced its expected PNG. The full-match CLI help was checked; a live model-backed match was not tested.

No project license is included in this package. Before public redistribution, select a license for the project code and confirm redistribution terms for bundled third-party assets, including the font.
