"""husk --postrender-script: EXR -> ACES SDR PNG (+ mp4 for sequences).

Runs inside husk after ALL frames complete, so it fires no matter how the
render was launched (H22 render scheduler, background, blocking, or even if
the Houdini session closes mid-render). Wire it via the USD Render ROP's
Husk tab > Post-Render Script parm; the OnCreated hooks set it by default
on new ROPs.

husk executes this with a `stage` global; the rendered EXR paths come from
the stage's RenderProduct productName attributes (time samples cover
sequences). Grading lives in nscr_post_convert (same folder).
"""
import os
import sys
import traceback

# husk execs this file without __file__, so the module dir is spelled out
_here = "Z:/Houdini/packages/houdini-nscr-tools/scripts/python"
if _here not in sys.path:
    sys.path.insert(0, _here)


def _exr_paths(stage):
    paths = []
    for prim in stage.Traverse():
        if prim.GetTypeName() != "RenderProduct":
            continue
        attr = prim.GetAttribute("productName")
        if not attr:
            continue
        times = attr.GetTimeSamples()
        vals = [attr.Get(t) for t in times] if times else [attr.Get()]
        for v in vals:
            v = str(v) if v else ""
            if v.lower().endswith(".exr") and v not in paths:
                paths.append(v)
    return paths


BONDLAB_OCIO = "S:/Library/Deployment/ocio/BondLab/bondlab.ocioz"


def _args():
    """Optional args after the script path in the Post-Render Script parm:
    --display "<display>" --view "<view>" [--config <path>]. With a view
    given, the config is --config, else $OCIO, else the BondLab config, so
    the BondLab looks (REVEAL, AgfaColor, ...) resolve. With no args the
    old fixed ACES 2.0 studio-config look is kept."""
    out = {}
    argv = list(sys.argv[1:])
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            out[k] = v
        elif a.startswith("--") and i + 1 < len(argv):
            out[a[2:]] = argv[i + 1]
            i += 1
        i += 1
    return out


def main():
    import nscr_post_convert as pc
    hfs = os.environ.get("HFS") or os.path.join(os.path.dirname(sys.executable), "..")
    hoiiotool = os.path.join(hfs, "bin", "hoiiotool.exe")
    exrs = [p for p in _exr_paths(stage) if os.path.exists(p)]
    if not exrs:
        print("[post_convert/husk] no rendered EXRs found on stage; nothing to convert")
        return
    args = _args()
    display = args.get("display") or pc.OIIO_DISPLAY
    view = args.get("view") or pc.OIIO_VIEW
    if args.get("view"):
        config = args.get("config") or os.environ.get("OCIO") or BONDLAB_OCIO
    else:
        config = pc.DEFAULT_COLORCONFIG
    pngs = []
    for exr in exrs:
        png = pc._make_png(hoiiotool, exr, config, display, view)
        if png:
            pngs.append(png)
    print("[post_convert/husk] %d/%d PNGs written (%s / %s, %s)"
          % (len(pngs), len(exrs), display, view, config))
    if len(pngs) > 1:
        mp4 = pc._make_mp4(pngs, stage.GetTimeCodesPerSecond() or 24.0)
        if mp4:
            print("[post_convert/husk] mp4: %s" % mp4)


try:
    main()
except Exception:
    traceback.print_exc()   # never fail the render over a conversion problem
