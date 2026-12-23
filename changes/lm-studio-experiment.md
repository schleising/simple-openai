# LM Studio experiment — hardcoded endpoint

Status: reverted in `6.7.0` (see the last section).
Date: 2026-12-23
Baseline: `v6.5.0` (`f163c91`)

Quick experiment only. This repoints the library at an LM Studio
instance instead of OpenAI, hardcoded, so it can be undone cleanly.
The version is bumped to `6.6.0` for this experiment (see
"Versioning" below); the release/tag itself is left to be made once
the user is happy with it.

Update (later the same day): the base URL was moved from the local
`http://127.0.0.1:1234` to `https://ai.schleising.net`, because the
local-only setup would not work for the intended use. `6.6.0` was
still unreleased at that point, so no further version bump was needed
for the URL change.

## Why

The user wanted to try the library against a model already loaded in
LM Studio (OpenAI-compatible API), with minimal changes — really just
the base URL. It was first pointed at the local
`http://127.0.0.1:1234`, then moved to `https://ai.schleising.net`
when the local-only setup proved unworkable. Probing the running
server showed one payload incompatibility that also had to be fixed
(see below). Image generation was explicitly out of scope.

## Changes

### `src/simple_openai/constants.py`

- `BASE_URL`: `"https://api.openai.com"` → `"https://ai.schleising.net"`
  (initially `http://127.0.0.1:1234`, moved the same day — see the
  update note at the top).
  `FULL_RESPONSES_URL` and `FULL_IMAGE_URL` are derived from this, and
  the async client uses it as the `aiohttp` session `base_url`, so both
  clients pick up the new endpoint. No other URL was hardcoded anywhere
  in `src/`.
- `DEFAULT_MODEL`: `"gpt-6.2-sol"` → `"meta/muse-glimmer-1.5"`.
  This was the only general-purpose chat model loaded in LM Studio
  (`muse-glimmer-1.5-30b-assistant` is a specialist variant and
  `text-embedding-nomic-embed-text-v1.5` is an embedding model).
  Per-instance and per-call `model=` overrides still work.

### `src/simple_openai/models/open_ai_models.py`

- Added a `TextFormat` model (`{"type": "text"}`) and a `format` field
  on `TextConfig`, so every request now sends
  `text: {"verbosity": "high", "format": {"type": "text"}}`.
  Without `text.format`, LM Studio rejects the request with
  `400 missing_required_parameter: text.format`. All other Responses
  fields already used (`reasoning.effort`, `prompt_cache_options`,
  `prompt_cache_breakpoint`, `developer` role, `instructions`,
  `store: false`, `max_output_tokens`) were accepted unchanged.

### `pyproject.toml`

- `version`: `6.5.0` → `6.6.0`. Every release in this repo's history
  is a distinct version-bump commit plus a `vX.Y.Z` tag, so the
  experiment needs its own version for clients to pick it up as an
  update. (The `v6.6.0` tag / GitHub Release is not created yet.)

### Docstrings (cosmetic, follow the default)

- `src/simple_openai/simple_openai.py` and
  `src/simple_openai/async_simple_openai.py`: constructor `model`
  docstring now names `meta/muse-glimmer-1.5` as the default.

### Tests

- `tests/test_responses_client.py`: default-model assertion updated;
  added an assertion that the request body carries
  `text.format == {"type": "text"}`.
- `tests/test_chat_manager.py`: default-model and dumped-`text`
  assertions updated to the new values.

## How it behaves now

- `SimpleOpenai(api_key, system_message)` and
  `AsyncSimpleOpenai(api_key, system_message)` talk to
  `https://ai.schleising.net` (an LM Studio instance behind a
  reverse proxy). A real API token is required: the key in the
  gitignored `lm_studio_key.txt` (loaded by the caller, never
  hardcoded) is sent as `Authorization: Bearer …`. Unauthenticated
  and dummy-key requests are rejected with `401`.
- `get_chat_response()` works against LM Studio itself, including the
  Responses shape (verified locally before the URL move). The
  `simple_openai.usage` logger still reports a `gpt-6.2-sol` USD
  estimate — meaningless for this model, but harmless; left
  untouched for minimality.
- `get_image_url()` / async `get_image_url()` are **not** supported:
  LM Studio does not implement `POST /v1/images/generations`. They
  were deliberately left as-is per instructions.

## Verification (2026-12-23, LM Studio running)

- Offline suite (live-key tests excluded):
  `.venv/bin/python -m unittest tests.test_responses_client
  tests.test_chat_manager tests.test_open_ai_models_schema
  tests.test_usage tests.test_tool_manager` — **35 tests, OK**.
  (pytest is not installed in `.venv`, so `unittest` was used.)
- Live smoke test against local LM Studio, no storage path, both
  clients, key from `lm_studio_key.txt`: answering "Reply with just
  the word: pong" — both returned
  `success=True, message='pong'` from `meta/muse-glimmer-1.5`.
- After the move to `https://ai.schleising.net`: the key now
  authenticates (no-token requests still get `401`), but the proxy
  initially returned `502 Bad Gateway` on `GET /v1/models` (5/5
  retries) while the local server answered `200` with the same
  model list — i.e. the upstream behind the proxy was unreachable,
  not a client or key problem. After a setting was changed in LM
  Studio, the remote endpoint came up: `GET /v1/models` and
  `POST /v1/responses` both return `200` with the key, and a live
  smoke test through the library — both sync and async clients,
  key from `lm_studio_key.txt`, no storage path, answering
  "Reply with just the word: pong" — returned
  `success=True, message='pong'` from `meta/muse-glimmer-1.5`.

## Versioning

`6.6.0` is this experiment's version. It exists so that code using
the client can update to it as a distinct release (tag `v6.6.0` +
GitHub Release, to be made once the user is happy). Never reuse
`6.5.0` or `6.6.0` for different code: clients install by version,
so a re-issued version number would not be picked up as an update.

## How to undo

The undo is itself a new release, not a return to `6.5.0`. Restoring
the old code alone (e.g. `git checkout -- <files>` or a plain
`git revert`) would also restore version `6.5.0` — a version that is
already published — so clients already on `6.6.0` would never see
the undo as an update and would keep using LM Studio.

Instead:

1. Restore the pre-experiment code (only the behavioural files):

   ```bash
   git checkout v6.5.0 -- src/simple_openai/constants.py \
     src/simple_openai/models/open_ai_models.py \
     src/simple_openai/simple_openai.py \
     src/simple_openai/async_simple_openai.py \
     tests/test_responses_client.py tests/test_chat_manager.py
   ```

   This brings back `https://api.openai.com`, `gpt-6.2-sol`, and
   the `text` payload without `text.format`. Keep this record file
   (`changes/lm-studio-experiment.md`) — it is the audit trail.
2. **Bump the version again** in `pyproject.toml`: `6.6.0` → `6.7.0`.
   The undo must be a higher version than the experiment, even
   though the code is functionally back to the `6.5.0` behaviour.
3. Run the offline test suite again (see Verification above).
4. Commit, tag, and release the undo as a new GitHub Release:

   ```bash
   git commit -m "Restore OpenAI endpoint/model and bump version to 6.7.0"
   git tag v6.7.0
   git push origin main --tags
   # then create the v6.7.0 GitHub Release
   ```

5. Code using the client then updates by upgrading to `6.7.0`
   (e.g. `pip install --upgrade git+https://github.com/schleising/simple-openai.git`),
   which moves it off the LM Studio build and back to OpenAI.

## Reverted in 6.7.0

The experiment was a success, but the changes were reverted as a new
release, following the procedure above: the six behavioural files
were restored from `v6.5.0` (back to `https://api.openai.com`,
`gpt-6.2-sol`, and `text` without `text.format`), the version was
bumped again to `6.7.0`, and the offline test suite was re-run.
This record file was kept as the audit trail.
