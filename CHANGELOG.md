# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/). While the version is 0.x, minor versions may change the content format; such changes are marked **Content format** and come with a migration where possible.

## [Unreleased]

## [0.2.0] - 2026-12-18

Toolchain upgrade of the flash-card app and a review fix. The content format is unchanged, so existing maps work as they are.

**Upgrading:** install Node.js 22.12 or newer, `git pull`, then run `npm install` in `src/flash-card-app` (or re-run `./setup <your map dir>` and keep your `.env`).

### Changed

- **Requires Node.js 22.12 or newer** (was 18). `./setup` now checks the version and stops with a clear message on older Node.
- flash-card-app now runs on Vite 8 (from 5), with `@vitejs/plugin-react` 6 and Vitest 5. No change to features or the content format.
- flash-card-app now runs on React 19 (from 18). No change to features or the content format.
- Other flash-card-app dependency updates: react-markdown 10, cross-env 10.
- flash-card-app now uses Tailwind CSS 4 (from 3); `tailwind.config.js` is gone (configuration lives in `src/index.css`) and `autoprefixer` is no longer needed. Screens look the same apart from 1–2 px spacing normalisations in Tailwind 4's base styles.

### Fixed

- flash-card-app: after a rating, the next card no longer shows its answer for a moment before turning face down.
- Docs no longer list graph cards as a feature: graph study is switched off in this version (`GRAPH_STUDY_ENABLED` in `src/flash-card-app/src/lib/config.js`).

## [0.1.0]

First public release.

### Added

- **graph-app**: concept-map editor for a folder of Markdown notes: nodes, directed edges, nested sub-maps, layouts and saved positions, Markdown + LaTeX notes, pasted images, Jupyter notebook previews, exercise nodes with a full-page editor, undo, keyboard shortcuts, and live reload of outside file changes.
- **flash-card-app**: SM-2 spaced-repetition review of the sub-maps marked `learningComplete`, with content and exercise cards; new cards in prerequisite (topological) order; daily new-card limit; statistics; freeze mode; printable card sheets; back-dated review sessions.
- **Content format** (schemaVersion 2): node folders with `index.md`, `graph.json`, `flash-meta.json` and `flash-settings.json`, documented in [docs/content-format.md](docs/content-format.md).
- `./setup` for first-run setup with a starter map, and `./ds` to run the apps and commit a separate content repo.

### Security

- Both servers listen on `127.0.0.1` only, Flask debug mode is off by default, and file access through both apps is confined to the configured map folder. See [SECURITY.md](SECURITY.md).

[Unreleased]: https://github.com/tuomascode/srs-graph-learning/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/tuomascode/srs-graph-learning/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/tuomascode/srs-graph-learning/releases/tag/v0.1.0
