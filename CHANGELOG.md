# Changelog

## [2.0.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.13.0...v2.0.0) (2026-12-26)

This release requires Home Assistant 2026.12.3, fixes missing entities and router connection problems, and makes diagnostics more informative and private.

### Breaking changes

- Home Assistant 2026.12.3 or newer is now required, so update it before installing; existing setups do not need to be configured again. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))

### New features

- Diagnostics now describe clients, Deco nodes and performance, and can be downloaded even when setup has failed. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))

### Improvements

- Diagnostics no longer include device names, IP addresses, MAC addresses, the router address or the user name. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- The setup form validates the router faster, as it no longer waits for CPU and memory figures. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))

### Bug fixes

- Deleted clients and returning Deco nodes now recover all their entities without reloading the integration. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- Deleting the device of a replaced main Deco no longer leaves its clients without entities until a reload. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- A client that becomes a Deco node, or a newly elected main Deco, now gets its entities without a reload. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- A device listed as both client and Deco node no longer logs errors or changes its name on every update. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- After the router address is changed through Reconfigure, reauthentication works again and the same router cannot be added twice. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- Reauthentication and reconfiguration now reload the integration only once, avoiding extra sign-ins that log you out of the Deco app. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- Pending updates no longer sign in to the router after the integration is unloaded or reloaded. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- Error messages and logs no longer expose the session token through the router request address. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- When the router answers setup with an error, the form now suggests checking the credentials instead of reporting a connection failure. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- An expired session answered with a web page now recovers automatically instead of failing until a reload. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- A router that does not report CPU and memory use no longer makes all entities unavailable or forces repeated sign-ins. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- A router outage is now logged once instead of on every update. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- Deleting a device while the integration is not loaded no longer fails with an unexpected error. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))
- The dashboard card is now refreshed whenever it changes, and outdated copies are no longer loaded alongside it. ([#176](https://github.com/roquerodrigo/ha-tplink-deco/pull/176))

## [1.13.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.12.2...v1.13.0) (2026-12-20)

### New features

- New option "Link clients to other integrations' devices", off by default, registers each connected device with its MAC address so Home Assistant links it to the same hardware from WiZ, Shelly or ESPHome; names, areas, labels and entities are kept. ([#171](https://github.com/roquerodrigo/ha-tplink-deco/pull/171))

## [1.12.2](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.12.1...v1.12.2) (2026-12-14)

The integration now requires Home Assistant 2026.12.2, creates new client device trackers disabled by default, and no longer logs a deprecation warning at startup.

### Breaking changes

- The minimum supported Home Assistant version is now 2026.12.2; update Home Assistant before upgrading the integration. ([#168](https://github.com/roquerodrigo/ha-tplink-deco/pull/168))

### Improvements

- Device trackers for newly seen clients are now created disabled, following Home Assistant 2026.12 behavior for router trackers; enable them on the devices you want to follow. Existing trackers keep their state. ([#168](https://github.com/roquerodrigo/ha-tplink-deco/pull/168))

### Bug fixes

- Home Assistant no longer logs a deprecation warning about device info on every start when the mesh nodes are registered. ([#168](https://github.com/roquerodrigo/ha-tplink-deco/pull/168))

## [1.12.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.12.0...v1.12.1) (2026-11-30)

### Improvements

- Updated the tplink-deco-api requirement to version 2.2.0, the release the integration is tested against; nothing the integration exposes changes. ([#162](https://github.com/roquerodrigo/ha-tplink-deco/pull/162))

## [1.12.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.11.0...v1.12.0) (2026-11-25)

The dashboard card now uses Home Assistant's native components, matching built-in cards and themes.

### Improvements

- The dashboard card is now built from Home Assistant's native components, matching the built-in tile cards and the active theme, with press feedback and keyboard access on every client. ([#157](https://github.com/roquerodrigo/ha-tplink-deco/pull/157))
- Download and upload speeds on the card follow the unit set on the entity and the user's number format; online clients use the color of a device at home and offline ones appear grey. ([#157](https://github.com/roquerodrigo/ha-tplink-deco/pull/157))

### Bug fixes

- The card's visual editor no longer discards configuration options it does not display. ([#157](https://github.com/roquerodrigo/ha-tplink-deco/pull/157))

## [1.11.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.10.2...v1.11.0) (2026-11-09)

This release adds password-free reconfiguration, fixes handling of interrupted router responses, and updates the tplink-deco-api dependency to 2.1.1.

### New features

- The Reconfigure form no longer requires the password: leaving it blank keeps the stored password, so other settings can be changed without retyping it. ([#146](https://github.com/roquerodrigo/ha-tplink-deco/pull/146))

### Improvements

- The integration now uses tplink-deco-api 2.1.1, which reports dropped or truncated router responses as communication failures. ([#148](https://github.com/roquerodrigo/ha-tplink-deco/pull/148))

### Bug fixes

- Router responses cut short during a poll are now reported as a regular update failure instead of an unexpected error with a full traceback, and the session is renewed. ([#148](https://github.com/roquerodrigo/ha-tplink-deco/pull/148))

## [1.10.2](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.10.1...v1.10.2) (2026-11-08)

### Bug fixes

- Setup of the integration is faster, since the router's slow performance reading no longer delays it; CPU and memory sensors show values shortly after startup. ([#144](https://github.com/roquerodrigo/ha-tplink-deco/pull/144))

## [1.10.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.10.0...v1.10.1) (2026-11-04)

### Bug fixes

- Mesh setup no longer fails on Home Assistant 2026.10 with several satellites, because satellites are no longer merged into the main node. ([#141](https://github.com/roquerodrigo/ha-tplink-deco/pull/141))

## [1.10.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.9.0...v1.10.0) (2026-11-01)

Client devices are now nested under the master Deco node, and the "Link devices by MAC address" option has been removed.

### Breaking changes

- Home Assistant 2026.10.4 is now the minimum supported version, and downgrading the integration is not supported once client devices have been converted. ([#133](https://github.com/roquerodrigo/ha-tplink-deco/pull/133))

### Improvements

- Client devices now appear nested under the master Deco node on the devices page, keeping their ids, entities, names, areas and labels. ([#133](https://github.com/roquerodrigo/ha-tplink-deco/pull/133))
- A client without its own area now takes the area of the master Deco node. ([#133](https://github.com/roquerodrigo/ha-tplink-deco/pull/133))
- Client devices no longer carry a MAC address connection. ([#133](https://github.com/roquerodrigo/ha-tplink-deco/pull/133))
- The "Link devices by MAC address" option was removed; Deco nodes always register their MAC addresses, including entries that previously had the option disabled. ([#134](https://github.com/roquerodrigo/ha-tplink-deco/pull/134))

## [1.9.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.8.0...v1.9.0) (2026-10-01)


### Features

* sync device registry metadata with the router ([6f6c442](https://github.com/roquerodrigo/ha-tplink-deco/commit/6f6c442dec56fa65e6222b536f3c3ad03bbd61df))


### Bug Fixes

* keep removed offline devices from coming back ([dc77d3a](https://github.com/roquerodrigo/ha-tplink-deco/commit/dc77d3a772e35ceb45dcc13b522cff9ef6e8700d))
* link client devices through via_device_id ([1b22831](https://github.com/roquerodrigo/ha-tplink-deco/commit/1b22831c22f75438cb6b808f1a33cbb172fcdaaf))


### Development Dependencies

* **deps-dev:** bump ruff ([1484e49](https://github.com/roquerodrigo/ha-tplink-deco/commit/1484e49d1c49fa420da895bcb53f709ed1f986cc))
* **deps-dev:** bump ruff in the python-development group ([7732d83](https://github.com/roquerodrigo/ha-tplink-deco/commit/7732d831706ce5a216c8826e8f1143fa1c9dccd5))
* **deps-dev:** bump ruff in the python-development group ([ce32f89](https://github.com/roquerodrigo/ha-tplink-deco/commit/ce32f8937e65e67ccaa1f165e9a8d064bf2c2113))
* **deps-dev:** bump ruff in the python-development group ([9a0b005](https://github.com/roquerodrigo/ha-tplink-deco/commit/9a0b005d21f3fadf40d10701908895214ca21aaf))


### Documentation

* add GitHub Sponsors button and support section ([aa59bd9](https://github.com/roquerodrigo/ha-tplink-deco/commit/aa59bd92ab3f1f436596bb8d693ec654d26cab67))


### Build System

* **release:** bump uv.lock through release-please ([13e6493](https://github.com/roquerodrigo/ha-tplink-deco/commit/13e64936e935fae1e49fcd175fd3da9073a8bc7f))

## [1.8.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.7.0...v1.8.0) (2026-08-24)


### Features

* **hacs:** ship the install zip with every release ([448210a](https://github.com/roquerodrigo/ha-tplink-deco/commit/448210a7bfcd2a4206b3e1184f08959463d19592))


### Development Dependencies

* **deps-dev:** bump ruff in the python-development group ([5e206f5](https://github.com/roquerodrigo/ha-tplink-deco/commit/5e206f53680a6c45dae2fa7a4e710a7f363c653d))

## [1.7.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.6.2...v1.7.0) (2026-08-19)


### Features

* **config:** make the update interval and request timeout configurable ([25acbe7](https://github.com/roquerodrigo/ha-tplink-deco/commit/25acbe759b484f7355212fea93bfcf4c537821a6))


### Bug Fixes

* **api:** keep a single router session across polls ([bf475c2](https://github.com/roquerodrigo/ha-tplink-deco/commit/bf475c2982fbacb160f52d2edac73877d897fd04))
* **device:** register the mesh nodes before any client device ([061daa9](https://github.com/roquerodrigo/ha-tplink-deco/commit/061daa9fb7f51fe92572fa1227bb2e4be0072770))


### Dependencies

* update every pinned dependency ([bc534cd](https://github.com/roquerodrigo/ha-tplink-deco/commit/bc534cd826365226449aefdfc3e5108a862e9bdc))


### Tests

* **init:** cover the configured update interval and request timeout ([a30f3e8](https://github.com/roquerodrigo/ha-tplink-deco/commit/a30f3e8b3e5f674b86948d92746e84a5730c1ee3))


### Miscellaneous Chores

* sync the lockfile with the released version ([ca5e79f](https://github.com/roquerodrigo/ha-tplink-deco/commit/ca5e79f3158f147a627ed94b355740c86a951917))

## [1.6.2](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.6.1...v1.6.2) (2026-08-19)


### Bug Fixes

* **sensor:** restore the total state class on the online clients sensor ([eac3021](https://github.com/roquerodrigo/ha-tplink-deco/commit/eac302104505edb89b3eb8a2722d0041a0812231))

## [1.6.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.6.0...v1.6.1) (2026-08-14)


### Bug Fixes

* **sensor:** count only the clients reported as online ([87be053](https://github.com/roquerodrigo/ha-tplink-deco/commit/87be0533a6e4482ec86e1abe69a8fce657266f39))


### Documentation

* drop the empty TODO list from the repository ([23d6a1d](https://github.com/roquerodrigo/ha-tplink-deco/commit/23d6a1d9951f0ee612c7b16c84cb2c20bbd105dd))
* normalize README header layout ([0340199](https://github.com/roquerodrigo/ha-tplink-deco/commit/0340199fe32b0e27127a52aa62786891db242fa0))

## [1.6.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.5.2...v1.6.0) (2026-08-07)


### Features

* **sensor:** mark the MAC and IP address sensors as diagnostic ([b6b3c98](https://github.com/roquerodrigo/ha-tplink-deco/commit/b6b3c987f57e29b5eee2b2d9bb615b8a5e89e91c))


### Bug Fixes

* **config_flow:** add a reauth flow for rejected credentials ([09788b5](https://github.com/roquerodrigo/ha-tplink-deco/commit/09788b5ad9deb856aacceb65a8a70414147f20da))
* **device:** guard the client and node lookups before the first refresh ([46bb1db](https://github.com/roquerodrigo/ha-tplink-deco/commit/46bb1dbf5da6127cf9bfac72ab255835d60932c9))
* report client presence from the router's online flag ([66efa9a](https://github.com/roquerodrigo/ha-tplink-deco/commit/66efa9ac8371c08823aef11062fb848019c61a93))


### Code Refactoring

* **const:** enable postponed annotation evaluation ([0d0ddc8](https://github.com/roquerodrigo/ha-tplink-deco/commit/0d0ddc82e468208cf110f92df473cc62f634f9da))
* **coordinator:** declare the grace and smoothing caches in a typed constructor ([bcf2c11](https://github.com/roquerodrigo/ha-tplink-deco/commit/bcf2c1154594574f6ff380182dc7fed567e6c425))


### Dependencies

* align the manifest SDK pin and HACS floor with the tested versions ([cc44bad](https://github.com/roquerodrigo/ha-tplink-deco/commit/cc44bad04e310bcd67793db064d393a545d0482f))


### Documentation

* align the project docs with the current implementation ([2ebe713](https://github.com/roquerodrigo/ha-tplink-deco/commit/2ebe71363e36e5787ed21b160a022230bdffca0d))


### Continuous Integration

* run checks on pull requests targeting any branch ([d7e9399](https://github.com/roquerodrigo/ha-tplink-deco/commit/d7e9399e65c7776338e0de293b8b373a5e7bc85c))
* run code scanning on pull requests targeting any branch ([157c159](https://github.com/roquerodrigo/ha-tplink-deco/commit/157c15980f2fe51202e359b03e47788c77e43851))


### Tests

* keep translation locales and entity translation keys in sync ([04daa47](https://github.com/roquerodrigo/ha-tplink-deco/commit/04daa479406dc94df34deb81bbf569c27136ba42))


### Miscellaneous Chores

* **card:** drop the unused card.title translation key ([a1acbbd](https://github.com/roquerodrigo/ha-tplink-deco/commit/a1acbbd0708621f94a372258b7a4b760f83f9c3d))
* run the setup script and pre-commit hooks through uv ([d77791c](https://github.com/roquerodrigo/ha-tplink-deco/commit/d77791cf3169995cb67c8fed594313a401675187))

## [1.5.2](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.5.1...v1.5.2) (2026-08-05)


### Bug Fixes

* register the bundled card as a Lovelace dashboard resource ([963e122](https://github.com/roquerodrigo/ha-tplink-deco/commit/963e1221ec68429ac13042a2fab965765259e17b))


### Development Dependencies

* **deps-dev:** bump pre-commit ([2ff6f08](https://github.com/roquerodrigo/ha-tplink-deco/commit/2ff6f08d4024e4652698e0ea87d44d70f26fa2ee))
* **deps-dev:** bump ruff ([2675d8d](https://github.com/roquerodrigo/ha-tplink-deco/commit/2675d8d37956f513b606b8caf26d796cb4d6adc2))
* **deps-dev:** bump ruff in the python-development group ([695b6e3](https://github.com/roquerodrigo/ha-tplink-deco/commit/695b6e38ce8fe5e393211d0f461b8b8797518b5e))


### Documentation

* update CLAUDE.md ([d31624a](https://github.com/roquerodrigo/ha-tplink-deco/commit/d31624ac875ec481199997423a63f68b164598bb))


### Continuous Integration

* assign open issues and pull requests to the repository owner ([4c73801](https://github.com/roquerodrigo/ha-tplink-deco/commit/4c738017b569bfa89fd84ace58b293a3e66920b2))
* call the shared auto-assign workflow instead of duplicating it ([724e8bc](https://github.com/roquerodrigo/ha-tplink-deco/commit/724e8bccd927633424f467aaf9d39d1a11c4ecef))
* drop the auto-assign job now handled by its own workflow ([1525190](https://github.com/roquerodrigo/ha-tplink-deco/commit/152519086367aba352437b1bcd08bc60bcbc0bab))
* drop the blank line left by the removed job ([1f5dad5](https://github.com/roquerodrigo/ha-tplink-deco/commit/1f5dad591772b8c2924921e5697edc5bdb015c6c))
* split the CI workflow into one file per concern ([d14944d](https://github.com/roquerodrigo/ha-tplink-deco/commit/d14944db5d8eb8dae44fbd256f3d6496c6403685))


### Miscellaneous Chores

* **deps-dev:** bump ruff to 0.16.0 ([58b218b](https://github.com/roquerodrigo/ha-tplink-deco/commit/58b218b402085297f968f467092f05338acf6cfa))
* move CI to the shared workflows repository ([5790a90](https://github.com/roquerodrigo/ha-tplink-deco/commit/5790a906e1f2a2533766280fa657c7684d00d50f))
* release on every conventional commit type ([630aa26](https://github.com/roquerodrigo/ha-tplink-deco/commit/630aa261b11291d35b60f33b6251c8f3a45b0500))

## [1.5.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.5.0...v1.5.1) (2026-07-15)


### Bug Fixes

* guard against duplicate custom element registration ([2ea8004](https://github.com/roquerodrigo/ha-tplink-deco/commit/2ea800488de6cca1a7d83b83ad5f82dab79524c1))

## [1.5.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.4.2...v1.5.0) (2026-07-12)


### Features

* add bundled Lovelace card for Deco clients ([2695b38](https://github.com/roquerodrigo/ha-tplink-deco/commit/2695b38d41f3a3baf74d8f07555351030f3b0403))
* add bundled Lovelace card for Deco clients ([a60f301](https://github.com/roquerodrigo/ha-tplink-deco/commit/a60f301fae9ac01cde7c173e38bcdc9badf12dee))
* allow removing offline devices from the UI ([027e74b](https://github.com/roquerodrigo/ha-tplink-deco/commit/027e74bd1c551058d728fd6a58dc247faecfcd13))
* allow removing offline devices from the UI ([a216439](https://github.com/roquerodrigo/ha-tplink-deco/commit/a2164391a3e379f65036c616d0f7e7350f28ecf6))


### Dependencies

* **deps:** bump pip from 26.1.1 to 26.1.2 ([4ddcc1c](https://github.com/roquerodrigo/ha-tplink-deco/commit/4ddcc1ca7ef07f9fca413e08503438618e73331d))

## [1.4.2](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.4.1...v1.4.2) (2026-07-03)


### Bug Fixes

* point manifest documentation and issue_tracker to integration repo ([9f26bac](https://github.com/roquerodrigo/ha-tplink-deco/commit/9f26bac0a404f3dcf9723593097c910fe989f4e6))

## [1.4.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.4.0...v1.4.1) (2026-05-25)


### Documentation

* fix and standardize README badges ([3e86082](https://github.com/roquerodrigo/ha-tplink-deco/commit/3e8608220db0614dd7009fb5faa73bf70f7acc4d))
* fix and standardize README badges ([c685377](https://github.com/roquerodrigo/ha-tplink-deco/commit/c68537739a69829304e1c538a85a65842cfd5db7))

## [1.4.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.3.1...v1.4.0) (2026-05-17)


### Features

* smooth download/upload speeds with exponential moving average ([7d69139](https://github.com/roquerodrigo/ha-tplink-deco/commit/7d69139753cf1ca7f340317ce2335143891fc555))


### Reverts

* undo branch rename attempts ([649dbe9](https://github.com/roquerodrigo/ha-tplink-deco/commit/649dbe9ccf36f7b1a5b836b59afd9874a2e10f4f))

## [1.3.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.3.0...v1.3.1) (2026-05-17)


### Bug Fixes

* remove unused type-ignore comment flagged by mypy ([11806b4](https://github.com/roquerodrigo/ha-tplink-deco/commit/11806b4bc7316954a7468c632894ceab7be8249f))
* resolve mypy and ruff lint errors ([6f5b2bc](https://github.com/roquerodrigo/ha-tplink-deco/commit/6f5b2bc8bfd28f1dd9c57828d9185112117f02f8))
* unmerge devices when link_devices_by_mac is disabled ([93183ee](https://github.com/roquerodrigo/ha-tplink-deco/commit/93183eec5caa14aefb9139deddcee4d797dff491))

## [1.3.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.2.0...v1.3.0) (2026-05-14)


### Features

* add option to disable MAC-based device linking ([3324f92](https://github.com/roquerodrigo/ha-tplink-deco/commit/3324f92614f66950d29d7d4724b4e6f2eaab99d0))
* **diagnostics:** add diagnostics platform with password redaction ([dc68ce2](https://github.com/roquerodrigo/ha-tplink-deco/commit/dc68ce230180e8689231ae26128a656a12cbf5f3))

## [1.2.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.1.2...v1.2.0) (2026-05-11)


### Features

* add total download and upload speed sensors ([3977374](https://github.com/roquerodrigo/ha-tplink-deco/commit/39773748edba8e0536d53a953f125f8132d5988b))
* total download and upload speed sensors ([aecfd8c](https://github.com/roquerodrigo/ha-tplink-deco/commit/aecfd8cc2cc9f8a1a7aab139261e3dbc9703124c))


### Dependencies

* bump tplink-deco-api to 1.1.0 ([7e2969c](https://github.com/roquerodrigo/ha-tplink-deco/commit/7e2969c4fc38fd1c6e57bbea73a8f92954507aaf))


### Documentation

* standardize CODE_STYLE.md template ([83cfeaa](https://github.com/roquerodrigo/ha-tplink-deco/commit/83cfeaaaf9e82689d93d3e6617faa1bc87b8aa72))
* standardize CODE_STYLE.md template ([0c0fd67](https://github.com/roquerodrigo/ha-tplink-deco/commit/0c0fd6730fa489fbc553f27751f143b7eba5e2d2))

## [1.1.2](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.1.1...v1.1.2) (2026-05-09)


### Bug Fixes

* apply unavailable grace period in coordinator, not per-entity ([#19](https://github.com/roquerodrigo/ha-tplink-deco/issues/19)) ([c86ae7c](https://github.com/roquerodrigo/ha-tplink-deco/commit/c86ae7cf6d27602714b102e31edc254707f09c35))

## [1.1.1](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.1.0...v1.1.1) (2026-05-08)


### Bug Fixes

* increase unavailable grace period to 600s for mobile wifi sleep ([a9b981a](https://github.com/roquerodrigo/ha-tplink-deco/commit/a9b981ae56f286bf84b7be85d8f039430d61067c))
* **sensor:** map non-enum connection_type values to None ([eea89b5](https://github.com/roquerodrigo/ha-tplink-deco/commit/eea89b5e0b37c043fb816133435113b07c5cd8b1))
* **sensor:** map non-enum interface values to None ([5f26113](https://github.com/roquerodrigo/ha-tplink-deco/commit/5f26113f5f0c4b72e9aae75e02f33769592f98e5))

## [1.1.0](https://github.com/roquerodrigo/ha-tplink-deco/compare/v1.0.2...v1.1.0) (2026-05-08)


### Features

* delay reporting devices as unavailable by 90s ([3864bd9](https://github.com/roquerodrigo/ha-tplink-deco/commit/3864bd99900d22c7bf53d1f10392f5b18ea31671))


### Bug Fixes

* **types:** resolve mypy errors surfaced by the new strict config ([f874410](https://github.com/roquerodrigo/ha-tplink-deco/commit/f8744107cf3f59d8d073073ec13715b97e18a4a1))


### Dependencies

* **deps:** bump github/codeql-action ([283d92d](https://github.com/roquerodrigo/ha-tplink-deco/commit/283d92db012386c1b5460a9c7bc838de81fb91fd))
* **deps:** bump mypy from 1.18.2 to 2.0.0 ([93c8445](https://github.com/roquerodrigo/ha-tplink-deco/commit/93c8445b80bf27914c4da4d449b1fe85ea12610e))
* **deps:** update pip requirement from &gt;=26.1 to &gt;=26.1.1 ([9547bdc](https://github.com/roquerodrigo/ha-tplink-deco/commit/9547bdcbb8d04e9986ef2026d83871d8fa96decb))
