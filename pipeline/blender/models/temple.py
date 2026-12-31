"""佛牙寺。refs/temple/1、5 的俯视与蓝调夜景。
朱柱白壁和深色直棂窗，低于正殿的门楼，通长的唐式深挑檐，灰筒瓦与金色卷脊，
红栏杆白腰线，屋顶四角各有一座方亭，中央重檐宝顶亭更高。为棋盘压缩纵深。
"""
from kit import *
from math import pi, sin, cos
def build():
    red=paint('#AE3426'); cream=ceramic('ivory'); gold=metal('#F1BC54')
    slate=mat('Glazed pan tile','#424955',rough=.38,coat=.2)
    P=[]
    def B(x,y,z,w,d,h,m,r=.004):
        P.append(box((w,d,h),(x,y,z),m,r,2))
    def roof(x,y,z,w,d,inset,H):
        # Hip roof with a shallow centre line and kicked-up corners
        def pt(side,u,t,dz=0):
            a=w/2-t*inset; b=d/2-t*inset
            X,Y=[(a*u,-b),(a,b*u),(-a*u,b),(-a,-b*u)][side]
            return (x+X,y+Y,z+H*(.56*t+.44*t*t)+H*.31*u**6*(1-t)**2+dz)
        def ring(t,dz=0):
            return [pt(s,j/20-1,t,dz) for s in range(4) for j in range(40)]
        P.append(loft([ring(0,-.027),ring(0,-.006)]+[ring(i/10) for i in range(11)],slate,sm=50))
        for s in range(4):
            P.append(tube([pt(s,k/20-1,0,-.019) for k in range(41)],.005,gold,seg=4,smooth_path=False))
            P.append(tube([pt(s,1,i/16,.005) for i in range(17)],.012,slate,seg=8,smooth_path=False))
            half=(w if s%2==0 else d)/2
            count=round(half/.013)
            for j in range(1,count):
                lateral=(j/count*2-1)*half
                end=min(1,(half-abs(lateral))/inset)
                path=[]
                for k in range(9):
                    t=k*end/8
                    path.append(pt(s,lateral/(half-inset*t),t,.0015))
                P.append(tube(path,.0055,slate,seg=4,smooth_path=False))
            corner=pt(s,1,0,.004)
            P.append(lathe([(0,-.013),(.012,-.009),(.014,.004),(.01,.016),(.006,.022),(0,.033)],gold,64,corner))
        if inset>.18:
            P.append(lathe([(0,0),(.029,0),(.028,.009),(.018,.013),(.022,.018),(.018,.031),(.009,.037),(0,.066)],gold,64,(x,y,z+H-.004)))
    def hall(x,y,z,w,d,h,n):
        B(x,y,z,w,d,h,cream)
        B(x,y,z+.016,w+.038,d+.038,.02,red)
        B(x,y,z+h-.035,w+.062,d+.062,.035,red)
        # Repeated bays on all four sides. X and Y are local to each wall.
        for side in range(4):
            a=side*pi/2
            span,depth=(w,d) if side%2==0 else (d,w)
            N=n if side%2==0 else max(1,round(d*n/w))
            pitch=span/N
            def local(u,v,h0):
                return (x+u*cos(a)+(depth/2+v)*sin(a),y+u*sin(a)-(depth/2+v)*cos(a),z+h0)
            def bar(u,v,h0,L,D,H,m,r=.002):
                P.append(box((L,D,H),local(u,v,h0),m,r,1,(0,0,a)))
            for k in range(N+1):
                u=k*pitch-span/2
                bar(u,.006,.01,.026,.025,h-.01,red,.004)
                bar(u,.01,h-.079,.042,.05,.015,red)
                bar(u,.025,h-.065,.026,.077,.017,gold)
                bar(u,.05,h-.05,.064,.029,.019,red)
                bar(u,.065,h-.037,.073,.024,.011,gold)
                if h>.18:
                    bar(u,.011,.012,.039,.037,.028,clay('stone'))
                    bar(u,.04,.07,.012,.016,.075,red)
                if k==N: continue
                c=u+pitch*.5; width=pitch*.57
                low=.026 if z<.1 else (.032 if h<.18 else .078)
                H=h-low-.077
                if H<.025: continue
                bar(c,.006,low-.007,width+.013,.018,H+.014,red)
                bar(c,.016,low,width,.008,H,glass('#63554A',night_glow=1.28))
                for f in range(-2,3): bar(c+width*f/6,.023,low,.004,.006,H,paint('#68251C'),.001)
                for f in (.23,.79): bar(c,.023,low+H*f,width,.006,.005,red)
            if z>.10 and h>.18:
                for level in (.083,.108,.136): bar(0,.043,level,span+.084,.011,.009,red)
                bar(0,.035,.056,span+.085,.029,.009,gold)
            bar(0,.035,h-.026,span+.065,.009,.006,lamp('#FFBD60',glow_k=.05,night_glow=3))
    B(0,0,0,1.32,1.19,.05,clay())
    for j in range(3):
        z=.047+j*.303; w=1.15-.045*j; d=.818-.028*j
        hall(0,.115,z,w,d,.27,7)
        roof(0,.115,z+.27,w+.25,d+.25,.165,.097)
    B(0,.115,.921,.956,.642,.084,cream)
    for i in (-1,1):
        for j in (-1,1):
            x=i*.385; y=.115+j*.276
            B(x,y,.944,.252,.24,.06,red)
            hall(x,y,.984,.25,.239,.174,2)
            roof(x,y,1.155,.42,.405,.19,.117)
    hall(0,.115,.98,.344,.32,.297,3)
    roof(0,.115,1.26,.54,.52,.16,.10)
    hall(0,.115,1.34,.236,.23,.098,2)
    roof(0,.115,1.43,.46,.45,.219,.132)
    P.append(lathe([(0,0),(.021,0),(.022,.038),(.032,.052),(.027,.063),(.015,.069),(.019,.079),(.01,.091),(0,.15)],gold,96,(0,.115,1.55)))
    for j in range(2):
        z=.047+j*.303
        hall(0,-.382,z,.852,.276,.259,5)
        roof(0,-.382,z+.258,1.065,.477,.15,.09)
    hall(0,-.382,.653,.375,.25,.142,3)
    roof(0,-.382,.787,.578,.433,.201,.124)
    # Stone steps and a recessed double leaf gate
    B(0,-.569,0,.578,.144,.02,clay('concrete'))
    B(0,-.548,.018,.53,.126,.021,clay())
    B(0,-.526,.038,.515,.121,.021,cream)
    B(0,-.541,.056,.208,.036,.201,paint('#762621'))
    for s in (-1,1):
        B(.046*s,-.564,.063,.085,.016,.164,red)
        B(.016*s,-.574,.126,.007,.01,.032,gold)
        for j in range(3):
            for k in range(3):
                B(s*(.024+.022*k),-.576,.171+j*.02,.007,.009,.007,gold)
    B(0,-.571,.228,.206,.02,.045,gold)
    B(0,-.583,.232,.196,.009,.037,paint('ink'))
    for j in range(-6,7):
        if abs(j)<2: continue
        x=j*.074
        P.append(lathe([(0,-.036),(.012,-.035),(.021,-.027),(.026,-.015),(.027,0),(.026,.015),(.021,.027),(.012,.035),(0,.036)],lamp('#E13D22',glow_k=.24,night_glow=3),64,(x,-.587,.203)))
        P.append(cyl(.005,.121,(x,-.587,.157),gold,.002))
    return [bake(P,'Buddha Tooth Relic Temple')]
REVIEW=dict(res=(820,820),samples=32,views=((-26,19),(36,31),(154,18),(-9,57)),close=[(-21,9,.44,(.45,.16,.29))])
