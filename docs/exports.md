# Exports and scale

Each completed build contains the same files as the two checked-in examples. Use the PNG for a heightfield workflow, or the OBJ when a mesh is more useful. Neither export includes collision, materials, foliage assets, or navigation data.

## Unreal Landscape

The dimensions and height encoding follow Epic's [Landscape Technical Guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/landscape-technical-guide-in-unreal-engine). The exporter writes a 16-bit grayscale PNG with 127 or 253 samples per side. Use 63 quads per section, 2 × 2 sections per component, and respectively 1 × 1 or 2 × 2 components. XY scale is 200 cm and Z scale is 32.

The stored code is `round(32768 + height_m * 100 * 128 / Z_scale)`. With Z scale 32, one code represents 0.25 cm, giving at most 0.125 cm rounding error. Heights outside the available range are rejected rather than clipped. Row zero is negative Y; positive Y is north. `landscape-import.json` repeats these settings for each build.

The PNG byte structure and decoded heights are tested. **Importing into Unreal's Landscape editor is still unverified.** Check orientation and scale in a small test map before using the output in a real project. The browser preview is not an engine compatibility test.

## Mesh and placement data

`terrain.obj` uses centimeters, Z up, +X east, +Y north. It has one shared vertex per sample and two upward-facing triangles per grid cell. It has no UVs or normals; calculate them in the destination tool. OBJ itself has no unit declaration, so configure centimeters explicitly when importing.

`placements.json` uses meters and the same centered coordinate frame. Candidates are at least 1 m above the configured water level, have slope no greater than 0.34 rise/run, and are at least 12 m apart. There are at most 110 candidates. These rules identify plausible starting points, not a complete biome or a guarantee that a particular prop fits.

`input.f32` and `height.f32` are little-endian row-major float32 elevations in meters. `erosion.json` records the sum before erosion and after float32 encoding. The sum is a useful conservation diagnostic; multiply by the cell area to interpret it as a volume approximation.

`manifest.json` records each artifact's SHA-256 and size, along with configuration and the native executable hash. It excludes itself. The SQLite database is local build history and is not required to view or import an exported folder.
