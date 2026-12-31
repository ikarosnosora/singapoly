import numpy as np
from PIL import Image,ImageDraw
im=Image.new('RGB',(1200,600),'#151621')
d=ImageDraw.Draw(im)
for i,k in enumerate(range(26,57,6)):
    with np.load('cache/%03d.npz'%k) as f:
        v=f['v']
        b=f['b'][f['r']>0]
    for j in range(2):
        for points,color in ((v,'#72839c'),(b,'white')):
            d.point([tuple(q) for q in np.array([100+200*i,235+300*j])+points[:,[j,2]]*[170,-170]],fill=color)
im.save('profile.png')
