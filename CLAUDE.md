# CLAUDE.md

Guidance for Claude Code (claude.ai/code) agents working in this repository.

## Always read `CODE_STYLE.md` first

Before creating, renaming or restructuring any file/class/function, **read [`CODE_STYLE.md`](./CODE_STYLE.md)**. It is the single source of truth for conventions: language, file organisation, naming, typing, properties vs `__init__`, imports, docstrings, comments, coordinator pattern, diagnostics layout, translations, lint workflow.

For user-facing topics (configuration, entities, the card), see [`README.md`](./README.md). Development setup and commands live in [`CONTRIBUTING.md`](./CONTRIBUTING.md).

This file deliberately avoids restating those rules — it only adds:

1. The verification workflow agents must run after every change.
2. The architectural reasoning that is not obvious from `CODE_STYLE.md` alone.

## Verification workflow

**After every code change, always run lint then tests, in that order, before declaring the task done:**

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
node --check custom_components/tplink_deco/www/tplink-deco-card.js
```

- Lint runs `ruff format`, `ruff check` and `mypy` — all configured in `pyproject.toml`. Fix any failure and re-run before moving on.
- `pytest` enforces a **90 % coverage gate** (`--cov-fail-under` in `pyproject.toml`).
- The card is plain JavaScript with no build and no tests; `node --check` is its syntax check, which CI does not run.

The first four mirror CI (`.github/workflows/ci.yml`). Skip them only when the change literally cannot affect lint or tests (e.g., README-only edits).

**Never test against a real router without being asked to.** Each login signs its owner out of the Deco app.

## Home Assistant version

The repository always runs on the **latest stable** Home Assistant. Check PyPI and bump before any other change. The version is written in three places that must be equal, and `tests/test_versions.py` fails when they are not:

1. `pyproject.toml` `[dependency-groups] dev`: `homeassistant==<X.Y.Z>`.
2. The same group: `pytest-homeassistant[bluetooth]==<X.Y.Z>`. Home Assistant publishes the harness with its own version number. The `bluetooth` extra pins `habluetooth`, which the harness patches: without it, a new lock resolves an incompatible release and every test fails.
3. `hacs.json`: `"homeassistant": "<X.Y.Z>"`, the minimum HACS enforces.

`pytest` and `pytest-asyncio` are not pinned directly, because the harness pins them; `pytest-cov` is, because it does not.

## The `tplink-deco-api` library

[`tplink-deco-api`](https://pypi.org/project/tplink-deco-api/) owns the protocol: the HTTP requests, the handshake, the encryption and the decoding. Read its source before changing `api/`.

- The pin is in **two places**: the `dev` group of `pyproject.toml` (what the tests run) and `requirements` of `manifest.json` (what Home Assistant installs). On Dependabot's pull requests `.github/workflows/manifest-requirements.yml` pushes a commit that carries the new pin into `manifest.json`. Any other bump updates both by hand; `tests/test_manifest.py` fails when they drift.
- It is **synchronous**, so every read runs in the executor.
- Its errors and its debug log quote the address of the request, which carries the session (`;stok=...`). `api/error_translation.py` never repeats them.
- `TransportError` is for the connection and for an HTTP status, which it carries in `status_code`. `ApiError` is an answer with an error code. An answer that is not JSON gets through as a plain `ValueError`.
- `AuthenticationError` means that the answer to a login had no session in it. A login the router refuses in any other way arrives as `ApiError` or `TransportError`, so the form tells the user to check the credentials for those too.
- It fills with an empty text or 0 what an answer leaves out.

## Architecture

The integration follows the HA `DataUpdateCoordinator` pattern; the packages are listed in `CODE_STYLE.md`. `models/` never imports `api/` or `coordinators/` at runtime, only under `TYPE_CHECKING`, which is what keeps the packages free of import cycles.

### One session

The router keeps **one session per account**: a login costs a handshake, signs the user out of the Deco app and ends the session of any other client. `TpLinkDecoApiClient` therefore keeps its session across the polls. A change must never add logins; `tests/router.py` counts them.

- There is another login when the router rejects the session (`ApiError`, `AuthenticationError`, HTTP 401 or 403), or on the poll after one that failed.
- **An answer that is not JSON ends a session that had given a snapshot**, since it may be how the router says that it expired. One that never gave any is kept, or a router that always answers so would cost a login per poll.
- **A performance that fails keeps the session too**, since the clients and the nodes had just been read over it. If it ended right there, the next poll finds out.
- An `asyncio.Lock` lets one snapshot run at a time, so who waits holds no thread. **The lock is released by the job, not by the caller**: cancelling a call that runs in the executor does not stop its thread.
- `async_close` waits for the snapshot in flight, which a reload would otherwise overlap: the old client would find its session rejected, sign in again and end the session of the new one. Home Assistant waits 10 s for it; past that the closed client still never signs in, not even in a job that was waiting for a thread.

### Protocol of the app

With a TP-Link ID in the entry, `TpLinkDecoAppApiClient` reads and changes what the router only offers to the Deco app, over TMP (SSH, TCP port 20001). It is **another connection with another account**, so it never touches the session above and `tests/app_router.py` stands in for it.

- Each poll or command opens a session and closes it, because the router drops an idle one within seconds. A lock keeps them one at a time.
- **Several wrong passwords lock the TP-Link ID for a while.** The form only tries it once the router accepted the web credentials, and a stored password is never reused for another e-mail.
- A setting the model does not offer answers with an `ApiError` and is `None` in `TpLinkDecoAppSnapshot`, which holds the frozen models of the library. Its entity is not created until a poll brings it (`is_offered`).
- `reconfigure` does not test the web credentials again when they are the ones in use: that login would end the session of the entry.
- `TpLinkDecoClientNamePush` sends the router the name the user gives to the device of a client. The other direction is `TpLinkDecoDeviceRegistrySync`.

### Performance

The router samples its CPU for about three seconds before answering. The first refresh skips it, and `async_setup_entry` leaves a full refresh running in the background, so CPU and memory are unavailable until it lands. Never read it concurrently with the other calls: the router then measures the load of serving them, and the CPU sensor roughly doubles. When the router does not give it, only those two sensors are unavailable.

### Who left a moment ago

A client or node missing from an answer stays in the snapshot with its last state for `UNAVAILABLE_GRACE_PERIOD_SECONDS`, because a phone that puts its Wi-Fi to sleep leaves the list. The coordinator is the only place that knows about it. An outage of the router itself has no grace period: every entity becomes unavailable on the first failed poll.

### Identity

- Clients and nodes are identified by MAC address, in the devices and in the entities.
- The unique id of the entry is the **address of the router**, because there is nothing better: the router gives no serial number, and the MAC address of the main node changes when the mesh elects another. Reconfigure therefore moves the unique id with the address, and reauth refuses another address.
- The entry version is 1.3. `migrations/link_devices_option.py` brings 1.1, which had an option since removed, to 1.2, and `migrations/host_unique_id.py` brings 1.2, whose unique id could be of an earlier address, to 1.3. When two entries hold the same address, one goes without a unique id, so both keep working. A minor version keeps a downgrade possible.
- There is no update listener: reauth and reconfigure reload through `async_update_reload_and_abort`, and a listener next to it reloads the entry, and signs in, twice.

### Devices

- **Clients are child devices** (`ChildDeviceInfo`) of the main node by default, so they have no `connections`. `async_get_device_by_identifier` only finds main devices; use `find_device`.
- **The registry refuses to move a child** to another parent, so a client keeps the parent it has when the mesh elects another main node. `devices/client_device_info.py` is the only place that chooses the node of a client.
- With `link_clients_by_mac` on, clients are **main devices** that carry their MAC address in `connections` and hang from the main node through `via_device_id`, so Home Assistant links them to the devices of other integrations. The registry converts a main device into a child but not back, so `TpLinkDecoClientMacLinking` removes and recreates each nested client before the platforms start. The registry restores its id, name, area, labels and disabled state. Turning the option off needs nothing.
- The conversion into a child is refused in the run that registered the main device: a client first seen while no main node was listed is nested on the next start.
- **A client that joins the mesh** still holds the identifier as a child device, which a main device cannot share, so `register_node` removes the child first. It runs in the setup and in the listener registered before the platforms, whose entities need the device of a new node.
- Home Assistant reads `device_info` only when an entity is added, so `TpLinkDecoDeviceRegistrySync` pushes later names and versions to the registry.

### Entities that come back

`TpLinkDecoEntityAdder` serves every platform. On every poll it asks the **entity** registry whether the entities of the nodes and of the online clients are still there. The user may have removed the device of a client while it was offline, or the device of a main node that was replaced, and Home Assistant deletes with it the clients nested under it, the online ones too. The device registry cannot answer: another platform may have registered the device again in the same update. An entity that Home Assistant refused is not tried again before a reload.

A client that is also a node shares the device of the node, and the two unique ids they have in common (`_mac` and `_ip`) belong to the node. The other entities of the client stay, because installations have them.

A node that becomes a client after it left the list is refused in the nested form until the next reload, since the registry never nests a device registered in the same run.

The router lists clients long after they leave, so an offline one gets entities only when it has a device; otherwise one the user removed would return on every restart.

### Bundled Lovelace card

`www/tplink-deco-card.js` is a zero-build web component. `card/registration.py` serves `www/` under `STATIC_URL_PREFIX` and registers the card as a Lovelace **dashboard resource**, before the first refresh, with the integration version and a fingerprint of the file in the URL. Resources are fetched on every dashboard load, so the card also works on pages opened while Home Assistant is still starting. It falls back to `add_extra_js_url` only when the resources are managed in YAML. The resource goes away with the last entry.

### Tests

`tests/router.py` is a router that keeps one session, under our real client: only `DecoClient` of the library is replaced. Make it fail with the errors the library really raises. `tests/test_compatibility.py` and `tests/test_compatibility_devices.py` hold what existing installations have stored and may only change together with a migration.

## Gotchas

- This repo has no `tool.uv.default-groups`, so a bare `uv sync` won't pull in `lint`. Use `scripts/setup` (which runs `uv sync --group dev --group lint`) to bootstrap a clone or the devcontainer.
