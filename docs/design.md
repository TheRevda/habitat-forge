# Design notes

## Why split the pipeline?

C++ handles the repeated neighborhood work. Python owns configuration and file formats. SQLite keeps a queryable record of what was produced. The browser is a small inspection surface, so viewing an existing build does not require installing the toolchain.

The terrain starts with five octaves of interpolated integer-hash noise. A basin and a curved channel shape the marsh preset; a ridge term distinguishes the highland preset. The seed controls noise and the candidate ordering. Build IDs and timestamps are intentionally different on every run. Identical configuration with the same toolchain produces the same numeric terrain; exact byte identity across different compilers and floating-point implementations is not promised.

## Erosion

For each cell and four connected neighbors, excess height above the repose threshold transfers 20% of that excess. Transfers accumulate in a separate delta grid before being applied. This avoids update-order bias and conserves the sum in double precision. Closed boundaries retain material. Float32 export introduces a small rounding difference, checked separately by the integration test.

This is thermal soil slumping. It does not simulate rain, rivers, sediment transport, or fluid flow. The visible water is a flat preview plane. Larger erosion counts smooth features; they do not turn this into a hydrology simulator.

## Recording a build

Exports are written into a fresh UUID folder. Only after they succeed does one SQLite transaction insert the build, artifact records, and candidate rows. Connections are explicitly closed, including on Windows where an open database can prevent temporary-folder cleanup. An interrupted export may leave an incomplete folder, but it does not create a successful history entry. The files and database are not a single filesystem transaction.

Useful local queries:

```sql
SELECT preset, COUNT(*) AS builds FROM builds GROUP BY preset;
SELECT id, seed, json_extract(metrics_json, '$.water_fraction') AS water_fraction
FROM builds ORDER BY created_utc DESC;
SELECT build_id, COUNT(*) AS candidates, MAX(slope) AS steepest
FROM placements GROUP BY build_id;
```

## Checks and remaining work

The native checks cover a flat field, peak smoothing, repeatability, conservation, nonnegative output, and invalid height/spacing inputs. Integration tests exercise the actual executable and decode the actual exported PNG rather than comparing a function to itself. They also inspect OBJ counts and scale, placement spacing, database rows, and corrupted artifacts.

The checked-in screenshot is an actual browser capture of the marsh example. WebGL2 rendering, the display toggles, and height/water sliders were checked manually over localhost HTTP. Direct file-URL opening could not be tested because the browser automation policy blocks that protocol. The page uses only local scripts and no fetch calls, but double-click launch remains unverified. Automated tests do not cover GPU rendering, and the viewer currently has no keyboard orbit controls. Mobile layout is supported by CSS but has not been validated on a physical phone.

Next useful additions would be an in-engine import fixture, painted habitat masks, spatial indexing for much larger placement sets, and an interactive build configuration panel. At this size, a simple distance scan is easier to inspect than an acceleration structure.
