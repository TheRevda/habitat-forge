# Habitat Forge

A small environment-authoring tool for making terrain you can inspect, export, and build again from a seed. I wanted a project that connects the visual side of modding with the less visible work: units, file formats, placement rules, and knowing which output came from which build.

![Marsh Basin in the actual offline WebGL preview](docs/images/preview.png)

**[Download the Windows demo](https://github.com/TheRevda/habitat-forge/releases/latest)** · [Export notes](docs/exports.md) · [Implementation and validation](docs/design.md)

## Try the demo

Extract the release ZIP and open `examples/marsh/index.html` or `examples/highland/index.html` in a browser with WebGL2 enabled. No installation, server, or internet connection is needed to view the scenes. Drag to orbit and scroll to zoom. The controls adjust the preview; they do not rewrite the exported terrain.

The gold points show candidate locations for habitat props. They are deliberately inspection markers: there are no tree or creature models in this project.

## What is here

- A C++17 thermal erosion pass that moves material between neighboring height samples, with closed boundaries.
- A Python build pipeline with two terrain presets, seeded noise, and slope/water/separation constraints for placement candidates.
- 16-bit grayscale PNG, centimeter-scale Z-up OBJ, raw float32 heights, and JSON exports.
- SQLite build history with configuration, metrics, native binary hashes, artifact checksums, and placement rows.
- An offline WebGL2 inspector with water, height exaggeration, and triangulation controls.

This is an independent portfolio tool. It does not use an Alderon SDK or claim compatibility with a private modding pipeline. The Landscape export follows Unreal's documented encoding; an actual Unreal Landscape import has not been tested yet.

## Build a new terrain

Python 3.10+ and a C++17 compiler are required to generate terrain. There are no third-party Python runtime packages.

On Windows, install Visual Studio's Desktop development with C++ workload and a Windows SDK, then run:

```powershell
./scripts/build_windows.ps1
python -m habitat build --native Build/habitat_erosion.exe --preset marsh --seed 2026 --water 16
```

The release includes a prebuilt Windows x64 `Build/habitat_erosion.exe`, so that first step can be skipped. From source, CMake is also supported:

```sh
cmake -S . -B Build -DCMAKE_BUILD_TYPE=Release
cmake --build Build --config Release
ctest --test-dir Build -C Release --output-on-failure
# Linux/macOS executable; on Windows use Build/Release/habitat_erosion.exe
python -m habitat build --native Build/habitat_erosion --preset highland --seed 914 --water 15
```

The command prints the new folder. Open its `index.html`. Grids are 127 or 253 samples per side, with 2 m spacing. A build takes a new UUID; previous output folders are retained.

```sh
python -m habitat audit examples/marsh
python -m habitat history out/builds.sqlite
```

An audit verifies the files listed in a manifest. It detects changed or missing artifacts; it is not a digital signature or proof of authorship.

## Validation

The native test runner checks seven erosion contracts. Eight Python integration tests check PNG decoding and height precision, OBJ geometry, mass conservation after float32 serialization, smoothing, placement constraints, SQLite records, checksum failures, deterministic generation, and invalid inputs. CI runs both suites on Windows and Linux.

```powershell
$env:HABITAT_NATIVE = (Resolve-Path Build/habitat_erosion.exe)
python -W error::ResourceWarning -m unittest -v tests_pipeline
```

The preview has also been opened and visually checked in a browser, including its placement and triangulation toggles. See [design notes](docs/design.md) for limits and tradeoffs.

MIT licensed. Terrain, shaders, code, and the preview screenshot are original project output; no external art assets are included.
