"""Run with blender as the working directory. Each invocation owns one lane."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"blender"))
os.environ.update(DRESS='1',FPS60='0')
import film, take_open
out=Path(__file__).resolve().parent
mode=sys.argv[1]
if mode=='opening':
    S,cfg,_=film.make('A1')
    film.setup(cfg,(540,960),24)
    film.draw(S,0,str(out/('A1-'+mode+'.png')))
else:
    take_open.TANK=str(Path(take_open.TANK).with_name('returnJ'))
    os.environ['SPAN']='78:113'
    if mode=='full':
        scene=take_open.table_scene
        def original(*args,**kw):
            kw['eaten']=False
            return scene(*args,**kw)
        take_open.table_scene=original
    S,cfg,_=film.make('J')
    width=int(sys.argv[2]) if mode=='final' else 1080
    film.setup(cfg,(width,width*16//9),40)
    if mode=='final':
        dest=out/('final' if width==1080 else str(width))
        dest.mkdir(exist_ok=True)
        for frame in range(7222,7280,2):
            film.draw(S,(frame-7056)//2,str(dest/f'{frame:04d}.png'))
    else:
        film.draw(S,111,str(out/(mode+'.png')))
        for j in sys.argv[2:]:
            film.draw(S,int(j),str(out/f'{mode}-{j}.png'))
