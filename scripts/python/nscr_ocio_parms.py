"""OCIO display/view pickers for the husk post-render PNG convert.

add(node) puts a "Post Convert" folder on a USD Render ROP with a Display
and a View menu read live from $OCIO (the BondLab config), and points the
Husk Post-Render Script parm at nscr_husk_post_convert.py with those two
values as arguments. Re-running add() on a node that has the parms only
re-points the script parm. Nothing is set when the script cannot be found.
"""
import os

import hou

_REL = "scripts/python/nscr_husk_post_convert.py"
BONDLAB_OCIO = "S:/Library/Deployment/ocio/BondLab/bondlab.ocioz"
DEFAULT_DISPLAY = "sRGB - Display"
DEFAULT_VIEW = "ACES 2.0 - SDR 100 nits (Rec.709)"
FOLDER = "nscr_postconvert_folder"


def post_render_script():
    """$NSCR_TOOLS/... when the package sets it (portable .hip files),
    else the file found on HOUDINI_PATH, else None."""
    root = os.environ.get("NSCR_TOOLS")
    if root and os.path.isfile(os.path.join(root, _REL)):
        return "$NSCR_TOOLS/" + _REL
    found = hou.findFile(_REL) if hasattr(hou, "findFile") else None
    return found.replace("\\", "/") if found else None


def _config():
    import PyOpenColorIO as OCIO
    return OCIO.Config.CreateFromFile(os.environ.get("OCIO") or BONDLAB_OCIO)


def display_menu(node):
    out = []
    try:
        for d in _config().getDisplays():
            out += [d, d]
    except Exception:
        out = [DEFAULT_DISPLAY, DEFAULT_DISPLAY]
    return out


def view_menu(node):
    display = node.evalParm("nscr_ocio_display") or DEFAULT_DISPLAY
    out = []
    try:
        for v in _config().getViews(display):
            out += [v, v]
    except Exception:
        out = [DEFAULT_VIEW, DEFAULT_VIEW]
    return out


def _menu_parm(name, label, func, default):
    return hou.StringParmTemplate(
        name, label, 1, default_value=(default,),
        item_generator_script="import nscr_ocio_parms\nreturn nscr_ocio_parms.%s(kwargs['node'])" % func,
        item_generator_script_language=hou.scriptLanguage.Python,
        menu_type=hou.menuType.Normal)


def add(node, script=None):
    script = script or post_render_script()
    if not script:
        return
    if node.parm("nscr_ocio_view") is None:
        ptg = node.parmTemplateGroup()
        folder = hou.FolderParmTemplate(FOLDER, "Post Convert")
        folder.addParmTemplate(_menu_parm("nscr_ocio_display", "PNG Display", "display_menu", DEFAULT_DISPLAY))
        folder.addParmTemplate(_menu_parm("nscr_ocio_view", "PNG View", "view_menu", DEFAULT_VIEW))
        ptg.append(folder)
        node.setParmTemplateGroup(ptg)
    node.parm("husk_tpostrender").set(1)
    node.parm("husk_postrender").set(
        '%s --display "`chs("nscr_ocio_display")`" --view "`chs("nscr_ocio_view")`"' % script)
