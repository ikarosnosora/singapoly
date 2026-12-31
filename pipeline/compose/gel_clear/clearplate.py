"""Isolated sharp background from the baked E dive. 20% optical overscan."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"blender"))
import film as M,bpy
S,cfg,_=M.make('E')
M.setup(cfg,(1296,2304),36,blur=False)
root=bpy.data.objects['Pack']
for ob in root.children_recursive:
    ob.visible_camera=False
    ob.visible_shadow=False
    ob.visible_glossy=False
    ob.visible_transmission=False
S.C.data.dof.use_dof=False
# Widen all baked lens keys, leaving the transforms and timing intact.
for curve in M.curves(S.C.data.animation_data.action):
    if curve.data_path=='lens':
        for key in curve.keyframe_points:key.co.y/=1.2
# Hold the transmitted ray bundle on the sun as the entrance pupil
# moves into the gel. Keep every baked translation.
for curve in M.curves(S.C.animation_data.action):
    if curve.data_path=='rotation_euler':
        for key in curve.keyframe_points:
            if key.co.x>289:
                key.co.y=curve.evaluate(289)
out=Path(os.getenv('SUN_OUT',Path(__file__).resolve().parent/'sun'))
out.mkdir(exist_ok=True)
with M.gpu():
    for f in [190,195,188,189,191,192,193,194]:
        M.draw(S,f,str(out/f'E{f:03}.png'))
