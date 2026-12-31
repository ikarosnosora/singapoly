from PIL import Image
from pathlib import Path
import sys
p=Path(__file__).parent
a=Image.new('RGB',(1620,480))
for i,f in enumerate((83,85,86,94,104,111)):
    prefix=sys.argv[1]
    name=prefix+('' if f==111 else '-'+str(f))+'.png'
    a.paste(Image.open(p/name).resize((270,480),Image.Resampling.LANCZOS),(i*270,0))
a.save(p/'sequence.jpg',quality=96)
