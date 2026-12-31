from PIL import Image
from pathlib import Path
import sys
p=Path(__file__).parent
after=Image.open(p/(sys.argv[1]+'.png')).convert('RGB')
before=Image.open(p/'full.png').convert('RGB')
after.save(p/'last.jpg',quality=97,subsampling=0)
boxes=[(210,187,566,529),(543,260,923,530),(383,65,748,334),(0,1462,522,1920)]
sheet=Image.new('RGB',(1224,4*556),'#29251e')
for i,box in enumerate(boxes):
 for j,im in enumerate([before,after]):
    crop=im.crop(box)
    s=min(600/crop.width,544/crop.height)
    crop=crop.resize((round(s*crop.width),round(s*crop.height)),Image.Resampling.LANCZOS)
    sheet.paste(crop,(j*612+306-crop.width//2,i*556+278-crop.height//2))
sheet.save(p/'plates.jpg',quality=96,subsampling=0)
