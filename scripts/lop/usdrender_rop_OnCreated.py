# Default on every new USD Render ROP: husk-side post-render script converting
# EXR -> ACES SDR PNG (+ mp4 for sequences). Runs inside husk so it fires for
# scheduler/background/blocking renders alike. Logic: scripts/python/
# nscr_husk_post_convert.py (paths from stage RenderProducts).
node = kwargs["node"]
if not node.evalParm("husk_postrender"):
    # Adds the Post Convert folder (PNG Display / PNG View menus from $OCIO)
    # and points Post-Render Script at nscr_husk_post_convert.py with them.
    import nscr_ocio_parms
    nscr_ocio_parms.add(node)
