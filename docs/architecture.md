<h1 align="center">Architecture</h1>
<p align="center"><img src="headers/development.svg" width="350" alt="Application architecture"></p>

This document describes the **repository baseline**. The separately published v1.0 application-source snapshots contain the newer exported application code and launcher. The repository baseline is not a complete reproducible source bundle for the current EXE.

## Desktop application

```mermaid
flowchart TD
    Start["main.py · Qt application entry point"]
    Window["island/ui/window.py · IslandWindow"]
    Screens["island/ui/screens · panel rendering"]
    State["island/core · data models, theme, timer, study"]
    Coord["island/services/coordinator.py · polling and workers"]
    Adapters["island/adapters · Windows media, audio, system, window"]
    Services["island/services · weather, lyrics, AI, QR, clipboard, updates"]
    Windows["Windows APIs / device reports"]
    Network["Optional external services"]
    Prefs["Local per-user preferences"]
    Start --> Window
    Window --> Screens
    Window --> State
    Window --> Coord
    Coord --> Adapters
    Coord --> Services
    Adapters --> Windows
    Services --> Network
    State --> Prefs
```

- The desktop entry point creates the Qt application and the island window. Drawing and interaction logic are isolated under `island/ui/`.
- Shared models and deterministic behavior are in `island/core/`. Service coordination uses worker executors and delivers results back to the UI thread.
- Windows adapters expose OS-reported media, audio, system, and window state; hardware-specific availability varies.
- The service layer handles optional online operations and local tools. Review [privacy](../PRIVACY.md) before changing network or local-storage behavior.
- Existing top-level compatibility modules under `island/` are retained; they are not moved automatically because imports and packaging rely on them.

## Separate web prototype

```mermaid
flowchart LR
    Web["src/ · React / TypeScript UI"]
    Server["server.ts · optional Express backend"]
    Provider["Configured Gemini service"]
    Web --> Server
    Server --> Provider
```

The web prototype has its own Node dependency graph, build steps and deployment guide. It is **not** the Windows EXE.

## Windows delivery

The baseline `build.py` uses the checked-in PyInstaller specification. The newer published asset uses a separate extracted application payload and per-user launcher. Its source snapshots and distribution limitations are documented in [Release readiness](RELEASE-READINESS.md). Do not publish a local development build as a replacement for the release.

See [Development](development.md), [Configuration](configuration.md), and [Repository audit](repository-audit.md).
