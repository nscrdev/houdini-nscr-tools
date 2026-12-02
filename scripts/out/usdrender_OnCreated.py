# Same husk-side post-render default for the /out-context USD Render ROP.
node = kwargs["node"]
if not node.evalParm("husk_postrender"):
    # Adds the Post Convert folder (PNG Display / PNG View menus from $OCIO)
    # and points Post-Render Script at nscr_husk_post_convert.py with them.
    import nscr_ocio_parms
    nscr_ocio_parms.add(node)
