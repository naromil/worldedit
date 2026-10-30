"""qckit — QC building and road templates, and a planner that lays them out on the 8-grid.

    plan.py      Plan: a character map of cells -> roads + buildings -> checked .schem/.nbt
    building.py  the building template (QC components in the Othplein house style); TEMPLATES
    road.py      the road template (the 7-wide negative space, addressed by lane)
    styles.py    the measured palettes: BUILDING_STYLES, ROAD_STYLES
    blocks.py    block-state helpers and the pane/fence/wall connection pass

See ../README.md ("qckit") and the quarterchunk-buildings skill, references/templates.md.
"""
from .building import FACADES, TEMPLATES                       # noqa: F401
from .plan import Plan                                         # noqa: F401
from .styles import BUILDING_STYLES, ROAD_STYLES               # noqa: F401
