# ha-tplink-deco

Home Assistant custom integration for TP-Link Deco mesh routers. Talks to the
router's local web API via the `tplink_deco_api` SDK.

## Key conventions (full list in CODE_STYLE.md)

- **One class per file**, English identifiers, `client_*` / `deco_*` prefixes.
- Base classes in `device/` are named `*Device` (not `*Entity`) and inherit
  `CoordinatorEntity`. Concrete entities multi-inherit `*Device + SensorEntity`
  (or BinarySensorEntity / ScannerEntity).
- **Always `@property`** instead of `_attr_*` assignments in `__init__`.
- **Absolute imports** for parent modules:
  `from custom_components.tplink_deco.device import …`
- All API calls go through a **single `DecoClient` session** in
  `api/client.py::get_snapshot()` to avoid concurrent auth conflicts.
- Coordinator data is always a `TpLinkDecoSnapshot` (clients + nodes +
  optional performance).
- Devices that disappear from the API are **offline, not removed** — entities
  stay registered, `available` returns False. Entity registration is
  listener-driven so devices that come back are picked up automatically.
  Users *can* manually delete an offline device from the UI:
  `async_remove_config_entry_device` in `__init__.py` only refuses removal for
  clients/nodes the router still reports as active; a removed device that
  reconnects later is simply re-registered. The router keeps listing clients
  long after they disconnect, so `client_registration_policy.py` only creates
  entities for a client that is online or still has a device — otherwise a
  removed offline device would come back on every restart.
- **Clients are child devices** (`ChildDeviceInfo`) of the master node by
  default, so they have no `connections`, and registry lookups must try
  `async_get_child_device_by_identifier` before
  `async_get_device_by_identifier`, which only searches main devices. The
  registry refuses to reparent, so a client keeps the parent it already has
  when the mesh elects another master.
- With the `link_clients_by_mac` config-entry option on (off by default),
  clients are instead **main devices** carrying their MAC in `connections` and
  hanging from their current node through `via_device_id`, so Home Assistant links them
  to other integrations' devices for the same hardware. The registry converts
  a main device into a child but not back, so `client_mac_linking.py` removes
  and recreates each nested client before the platforms start (the registry
  restores its id, name, area, labels and disabled state); turning the option
  off needs nothing.
- **The node of each client** comes from `client_node_coordinator.py`, a second
  coordinator on a fixed 5-minute schedule that reads `client_list` node by node
  through `api/client.py::get_clients_by_node()`, in the same session. The
  router wants the node MAC hyphenated, as `device_list` reports it.
  Every node also repeats the full list of disconnected clients, with
  `wire_type` `unknown`; they must be dropped. `access_host` is `1` for every
  client on a BE65, so it cannot replace this. Only clients linked by MAC follow
  their node (`client_node_linking.py`), because child devices cannot be
  reparented.
- The bundled Lovelace card (`www/tplink-deco-card.js`) is served from
  `custom_components/tplink_deco/www` via a registered static path and
  registered as a **Lovelace dashboard resource** by `card_registration.py`
  during `async_setup_entry` — users don't need to add a dashboard resource
  by hand. Dashboard resources are fetched on every dashboard load, so the
  card also works for pages opened while Home Assistant is still starting;
  `add_extra_js_url` remains only as the fallback for YAML-mode resources,
  which cannot be managed programmatically. The resource URL is cache-busted
  with `?v=<integration.version>` on every release.

## Dev environment

```bash
source .venv/bin/activate
bash scripts/develop                          # starts HA at http://localhost:8123
uv run ruff format .                          # format
uv run ruff check . --fix                     # lint
uv run mypy custom_components/tplink_deco     # type-check
uv run pytest                                 # coverage flags come from pyproject.toml
```

The SDK installs as `tplink_deco_api` in the venv (renamed from `tplink_deco`
to avoid colliding with this component's namespace).

The SDK version is pinned in **two places**:
`manifest.json`'s `requirements` (what HA actually installs at runtime) and
the `tplink-deco-api` entry in `pyproject.toml`'s dev group (what tests run
against). Dependabot only bumps the `pyproject.toml`/`uv.lock` pin; on
Dependabot's own pull requests the `manifest-requirements.yml` workflow then
pushes a commit carrying the new pin over to `manifest.json`. Bumping the SDK
by hand requires updating `manifest.json` too.
`tests/test_manifest.py` enforces the parity (and the `hacs.json` floor), so
CI fails whenever the two pins drift.

## Update interval and session

The poll interval (default 20 s) and the per-request timeout (default 30 s)
come from the config entry (`scan_interval` / `timeout`, editable through the
config flow) and are read in `__init__.py`.

The router only accepts **one session per account**, so `api/client.py` keeps a
single `DecoClient` logged in across polls: re-authenticating every cycle costs
a full handshake and kicks the user out of the Deco app. The session is renewed
only when the router rejects it (auth error, API error, or HTTP 401/403), and
dropped whenever a poll fails so the next one starts clean.

The router's performance endpoint samples CPU for about three seconds before
answering, so the first refresh skips it to keep setup fast and
`async_setup_entry` runs a full refresh in the background right after; the
CPU and memory sensors stay unavailable until it lands. Never read it
concurrently with the other calls: the router then measures the load of
serving them and the CPU sensor roughly doubles.
