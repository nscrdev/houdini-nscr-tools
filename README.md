# NSCR Tools

A personal, ongoing collection of Houdini scripts, digital assets (HDAs), and tools by Nick Scarcella. This package is under active development — assets are added, revised, and refined as new production needs come up, so expect things to change.

## What's inside

- `otls/` — Houdini Digital Assets (HDAs)
  - `Recipes.hda` — bundled procedural recipes
  - `cop_NSCR.make_tile.1.0.hda` — COP tile maker
  - `ns_mesh_to_svg.hda` — **NS Mesh to SVG** (SOP): mesh → interactive vector SVG / rasterised PNG
  - `nscr_camera_rig.hda` — **NSCR Camera Rig** (LOP): crane, dolly, pan and tilt head, lens, focus and shake for one camera
  - `nscr_camera_focus.hda` — **NSCR Camera Focus** (LOP): keeps a camera's focus distance locked on a target
  - `nscr_camera_blend.hda` — **NSCR Camera Blend** (LOP): one new camera that moves between any number of input cameras
  - `nscr_camera_setup.hda` — **NSCR Camera Setup**: a recipe that drops a Camera LOP with a Camera Rig wired after it
- `presets/` — Houdini parameter presets
- `toolbar/` — custom shelf tools
  - **COPS Mat Exports** (`nscr_tools.shelf`) — auto-builds texture-export chains downstream of COP Preview Materials
  - **File Version Up** (`nscr_tools.shelf`) — bumps selected file-referencing nodes to the latest version on disk
- `scripts/python/` — importable Python modules backing the shelf tools
  - `nscr_material_exports.py` — logic for the COPS Mat Exports tool
  - `nscr_file_version_up.py` — logic for the File Version Up tool
  - `nscr_flipbook.py` — **Flipbook camera token**: active-viewport camera name for flipbook output paths
- `python3.11libs/`, `python3.13libs/` — Houdini Python startup (one per Houdini Python version; Houdini 22 uses 3.13)
  - `pythonrc.py` — registers `hou.flipcam()` at launch so expressions can call it

## Shelf tools

### COPS Mat Exports

Auto-builds texture-export chains downstream of selected COP **Preview Material**
(`previewmaterial`) nodes, so you don't have to wire up the unpack/null/ROP
plumbing by hand for every material.

**Usage:** in a COP network, select one or more Preview Material nodes and click
**COPS Mat Exports** on the *NSCR Tools* shelf.

**What it does** — for each selected material it detects the *active* channels,
then builds, named after the material:

| Node | Type | Purpose |
|------|------|---------|
| `<MAT>_Unpack` | `cableunpack` | one field per active channel |
| `<MAT>_Unpack_<Channel>` | `null` | one tap per unpacked field |
| `<MAT>_<Channel>` | `rop_image` | one image output per channel |

**Active-channel detection** — a channel is exported when **either** its input is
wired **or** its `default_*` parameter differs from the factory default. Everything
left at default and unconnected is skipped.

**Field types** — color/vector channels (basecolor, normal, the `*_color` tints)
unpack as RGB `vector`; scalar channels (metalness, roughness, coat, …) unpack as
Mono `float`.

**Colorspace / format** — handled per channel:

- **Color channels** (basecolor + all `*_color` tints) → **PNG**, `colorconversion`
  set to *Bake to OpenColorIO Display/View* (display tonemapping applied), **Data
  Size** forced to *16-bit integer*.
- **All other (data) channels** (metalness, roughness, coat, normal, …) → **EXR**,
  `colorconversion` set to *Raw*, **Data Size** forced to *16-bit float*.

Data Size is set explicitly (never left on *Automatic*) so outputs don't silently
drop to 8-bit and band.

ROPs are written to `$HIP/mat/$HIPNAME/$HIPNAME.$OS.$F4.<ext>` at 1024×1024, with
`ACEScg` working space and the `sRGB - Display` / `ACES 1.0 - SDR Video` view
transform.

**Re-running (incremental)** — the tool is safe to run repeatedly. On a material
that already has a `<MAT>_Unpack`, it detects any *newly* active channels (e.g. a
default you've since changed) and appends them — new cableunpack field, null tap,
and ROP — without disturbing the channels already built. Existing fields keep
their output index, so existing taps never shift. A material with nothing new to
add reports *up to date*. (Channels you later revert to default are left in place,
not removed.)

### File Version Up

Nuke-style "version up" (think `alt`+`↑` on a Read node) for any file-referencing
node. Select one or more nodes and click **File Version Up** on the *NSCR Tools*
shelf — each node's file path is bumped to the **latest version that exists on
disk**, and a summary dialog reports what changed.

**Usage:** select one or more supported nodes and click **File Version Up**. Works
on:

| Context | Node | File parm |
|---------|------|-----------|
| MaterialX builder (VOP) | `mtlximage` / `mtlxtiledimage` | `file` |
| Copernicus COPs | `file` | `filename` |
| Classic COP2 | `file` | `filename1` |

**Version detection** — a version token is `vNNN` (either case) found **anywhere**
in the path: in a folder (`.../v003/...`), in the filename (`..._v003.exr`), or
both. When a path has more than one token (e.g. matching folder *and* filename),
they all move together to the same new version. The tool globs the disk for the
highest version that actually exists and jumps straight to it.

**Frame & UDIM handling** — frame/tile *tokens* (`$F`, `$F4`, `%04d`, `####`,
`<UDIM>`) are left untouched, since the node resolves them at cook time. A
*literal* frame number (e.g. `.0001.`) is different: the real frame can change
between versions, so the tool adopts the new version's actual frame on disk (the
lowest, if several) — the bumped path always points at a file that exists.

**Preserved exactly** — relative paths stay relative and absolute stays absolute;
variables like `$HIP` are kept unexpanded; and the version's zero-padding width is
maintained (`v3` → `v12`, `v003` → `v012`).

**Reporting** — the summary dialog groups results into *Updated to latest*,
*Already latest*, *No version token found*, and *Skipped* (anything selected that
isn't a supported file node), each listed by node name and version.

### Flipbook camera token

Houdini has no built-in `$CAM`-style variable for the active viewport camera, so
this package provides one: `hou.flipcam()`, registered at startup by
`pythonrc.py` (in `python3.11libs/` and `python3.13libs/`). Use it in a flipbook **Output Files** path via a
backtick expression:

```
$HIP/flipbook/$HIPNAME/$HIPNAME.`pythonexprs("hou.flipcam()")`.$F4.jpg
```

which resolves to e.g. `myshot_v005.cam1.0013.jpg`.

**Behaviour** — prefers the Scene Viewer on the active pane tab, then falls back
to background viewers; returns the first camera found, or `nocam` when no viewer
is looking through a camera (free perspective view). Works in both OBJ viewports
(camera nodes) and Solaris/LOP viewports (USD camera prims).

**Why `hou.flipcam` and not `hou.session`** — `hou.session` is rebuilt from the
hip file on every scene load, so anything registered there dies when you change
scenes. Attributes on `hou` persist for the whole process. The expression also
deliberately contains no single quotes: Houdini's `flipbook.pref` wraps the
output path in single quotes when you *Save as Default*, and nested single
quotes get backslash-escaped and don't survive the round-trip.

## Digital assets

### NS Mesh to SVG

A SOP HDA that converts a mesh into a **true-vector SVG** — each polygon becomes
one SVG `<path>`, so you keep crisp, editable, colored shapes rather than a traced
raster. It can also rasterise the same projected polygons straight to **PNG**.

Vector-export technique adapted from and credited to **Konstantin Magnus** —
[Convert meshes to vector graphics](https://procegen.konstantinmagnus.de/convert-meshes-to-vector-graphics).

**Usage:** drop down an **NS Mesh to SVG** SOP, feed it geometry, set the options,
and click **Save SVG** or **Save PNG**.

**Projection** — how geometry is flattened to the 2D canvas:

| Mode | Behaviour |
|------|-----------|
| **Direct 2D (XY)** *(default)* | Fits the XY bounds to the canvas, preserving aspect (best for flat art / logos). Uses the **Margin** border. |
| **Camera Projection** | Projects through a chosen **Camera** via `toNDC` (any 3D mesh); stores depth for correct painter-order overlap. |

**Grouping** (`Group By`) — controls how polygons are collected into SVG `<g>`
elements (each group shares a hover highlight): *Auto* (existing `class` attribute
if present, else per-connectivity island), *Existing class attrib*, *Connectivity*,
or *Single group*.

**Style** — `Fallback Fill` (used when the geometry has no `Cd`), `Draw Stroke` +
`Stroke Width`, `Fill Opacity`, and `Hover Opacity` (SVG hover state).

**SVG Output** — writes to the `SVG File` path (default `$HIP/svg/$OS.svg`) with a
hover-opacity CSS block, grouped `<g>`/`<path>` elements, and per-polygon fill.

**PNG Output** — renders with `Transparent Background` (real alpha) or a solid
`Background Color`, optional `Antialias (2x)` (renders at 2× and downscales), to the
`PNG File` path (default `$HIP/svg/$OS.png`).

### NSCR Camera Setup

Four pieces for working with cameras in Solaris. All of them appear in the Tab
menu under **NSCR**.

**NSCR Camera Setup** is the quick start. It is a tool recipe that puts down a
Camera LOP at the origin with an **NSCR Camera Rig** wired after it, already
pointed at that camera.

**NSCR Camera Rig** (`nscr::camera_rig::1.0`) puts a camera on a crane that also
works as an orbit. Wire it after any camera. It changes that one camera prim and
does not make a new one.

| Page | What it controls |
|------|------------------|
| **Rig** | Rig base (the orbit centre, a point or a prim to ride on), dolly / truck / pedestal track moves, crane swing, lift and arm length, and a pan and tilt head with optional Look At |
| **Lens** | Optional overrides of focal length and aspect ratio |
| **Focus** | Writes `focusDistance` (and optionally F-Stop), measured along the view axis before shake. By default focus follows the Look At point |
| **Shake** | Fractal noise in the camera's own space, with separate intensity for position and rotation. **Loop** makes the shake repeat cleanly over a frame range |

- **Match Input Camera** sets the rig controls so the output is the shot you
  already have, so you can start from a placed camera and refine it.
- **Enable Rig** off keeps the input transform, so the node can do focus or shake
  only.
- **Show Guides** (off by default) draws non-rendering guides for the rig base,
  the Look At target, the focus target and the crane arm.

**NSCR Camera Focus** (`nscr::camera_focus::1.0`) is the focus part on its own.
Wire it after a camera and it keeps Focus Distance locked on a target on every
frame, with an orange guide sphere (not rendered) at the focus point. Select the
node and press Enter in the viewport to move the target.

Karma only shows depth of field when the F-Stop is above 0. Both nodes have an
**Override F-Stop** toggle to set it on the node instead of on the camera.

**NSCR Camera Blend** (`nscr::camera_blend::1.0`) makes one new camera that moves
between all the cameras on its input. Merge any number of cameras and wire the
merge into it. Your own cameras do not change.

| Control | What it does |
|---------|--------------|
| **Blend** | 1 is the first camera, 2 is the second, 1.5 is halfway. Key it to animate the move |
| **Path** | **Arc Around Center** goes around a point, so the camera does not cut through the subject. **Straight Line** goes directly |
| **Motion** | Even, ease at each camera, or a smooth curve through three or more cameras |
| **Cameras From** | All cameras on the input in scene order, or your own list and order |
| **Output Camera** | The path of the new camera. Look through it and render with it |

The lens, focus distance, F-Stop, exposure, clipping range and shutter blend too.

## Installation

NSCR Tools is structured as a standard Houdini package. You can install it one of two ways.

### Option 1: Houdini package file (recommended)

1. Clone this repo somewhere stable on disk:

   ```sh
   git clone https://github.com/nscrdev/houdini-nscr-tools.git
   ```

2. Find your Houdini user prefs directory (the version below is an example — match your Houdini version):

   - Windows: `C:\Users\<you>\Documents\houdini20.5\`
   - macOS: `~/Library/Preferences/houdini/20.5/`
   - Linux: `~/houdini20.5/`

3. Inside that directory, create a `packages/` folder if it doesn't already exist, then add a file named `nscr_tools.json` with this content (update the path to wherever you cloned the repo):

   ```json
   {
       "env": [
           {
               "NSCR_TOOLS": "C:/path/to/houdini-nscr-tools"
           }
       ],
       "path": "$NSCR_TOOLS"
   }
   ```

4. Restart Houdini. The HDAs will load automatically.

### Option 2: Manual `HOUDINI_PATH`

If you'd rather not use packages, add the repo path to your `HOUDINI_PATH` environment variable (semicolon-separated on Windows, colon-separated on macOS/Linux), making sure `&` is preserved at the end so Houdini's defaults still load:

```
HOUDINI_PATH=C:/path/to/houdini-nscr-tools;&
```

## Updating

```sh
cd /path/to/houdini-nscr-tools
git pull
```

Then restart Houdini.

## License

MIT — free and open. See [LICENSE](LICENSE).

## Notes

This is a personal toolkit shared in the open. There is no support guarantee, no stability guarantee, and assets may change without notice. If you find something useful, great — feel free to open an issue or PR.
