"""Draw the pixel landscapes of Armenia, one for each learning area (static/img/places/).

    python scripts/draw_places.py

Drawings, not photographs: Yerevan with Ararat, the hills near Dilijan, Lake Sevan and the Ararat valley.
The numbers place each shape; the same seed always gives the same picture.
"""
import math
import random
from pathlib import Path

from PIL import Image
W,H=360,170
B=[[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]
hx=lambda c:tuple(int(c[i:i+2],16) for i in (1,3,5))
class P:
    def __init__(s,seed): s.i=Image.new("RGB",(W,H)); s.p=s.i.load(); s.r=random.Random(seed)
    def dot(s,x,y,c):
        if 0<=x<W and 0<=y<H: s.p[x,y]=hx(c)
    def rect(s,x,y,w,h,c):
        for a in range(int(x),int(x+w)):
            for b in range(int(y),int(y+h)): s.dot(a,b,c)
    def sky(s,cols,y1):
        for y in range(H):
            t=min(.999,y/y1)*(len(cols)-1)
            for x in range(W): k=int(t); s.dot(x,y,cols[min(len(cols)-1,k+(1 if (t-k)*16>B[y%4][x%4]+.5 else 0))])
    def ridge(s,base,amp,c,c2=None,f=1.0,ph=0):
        top=[]
        for x in range(W):
            y=base-amp*(.5*math.sin(x*.017*f+ph)+.3*math.sin(x*.041*f+ph*2.1)+.12*math.sin(x*.11*f+ph)+.06*math.sin(x*.31*f))
            top.append(int(y))
            for b in range(int(y),H): s.dot(x,b,c2 if c2 and (b-y)*1.1<B[b%4][x%4]*.6 else c)
        return top
    def ararat(s,cx,base,h,body,shade,snow,snow2,slope=1.9):
        def prof(x):
            big=h*(1-(abs(x-cx)/(h*slope))**.82)
            sm=h*.62-abs(x-cx-h*1.75)/1.6
            return max(big,sm)+1.5*math.sin(x*.5)+1.2*math.sin(x*.23)
        for x in range(W):
            t=prof(x)
            peak=cx if h*(1-min(1,abs(x-cx)/(h*slope))**.82)>h*.62-abs(x-cx-h*1.75)/1.6 else cx+h*1.75
            for k in range(int(max(0,t))):
                y=base-k; lim=h*(.55 if peak==cx else .47)+5*math.sin(x*.42)+4*math.sin(x*.17+1)
                lit=x<peak+3*math.sin(k*.4)
                s.dot(x,y,(snow if lit else snow2) if k>lim else (body if lit else shade))
    def tree(s,x,y,r,c,c2):
        for a in range(-r,r+1):
            for b in range(-r,r+1):
                if a*a+b*b<=r*r+s.r.randint(-3,2): s.dot(x+a,y-r+b,c2 if a+b<-r*.3 else c)
        s.rect(x,y,1,3,"#4A3527")
    def fir(s,x,y,h,c,c2):
        for k in range(h):
            w=int((k%5+k*.45)*.62)
            for a in range(-w,w+1): s.dot(x+a,y-h+k,c2 if a<0 else c)
    def church(s,x,y,k,wall,shade,roof):
        s.rect(x,y-9*k,16*k,9*k,wall); s.rect(x+11*k,y-9*k,5*k,9*k,shade)
        for i in range(3*k): s.rect(x-1+i,y-9*k-i,16*k+2-2*i,1,roof)
        s.rect(x+5*k,y-17*k,6*k,6*k,wall); s.rect(x+9*k,y-17*k,2*k,6*k,shade)
        for i in range(6*k): s.rect(x+5*k-1+i*.55,y-17*k-i,max(1,6*k+2-i*1.1),1,roof)
        s.rect(x+7*k,y-5*k,2*k,5*k,"#3A2A22"); s.rect(x+7*k,y-15*k,1*k,3*k,"#3A2A22")
def yerevan():
    d=P(4); d.sky(["#7FB6C4","#A9CDCB","#E9DDBE","#F6C893"],110)
    d.ararat(120,112,86,"#8FA9B5","#7B95A6","#FFFFFF","#D5E2E6")
    d.ridge(112,6,"#A8A88C","#BDB795",1.4,1)
    x=-6
    for row,(yb,hmin,hmax,cols) in enumerate([(132,20,38,["#D9A27C","#E3B48D","#CF9270"]),(172,34,62,["#CB7A55","#DB9468","#BE6A4B","#E0A57B"])]):
        x=-8
        while x<W:
            w=d.r.randint(26,46); h=d.r.randint(hmin,hmax); c=d.r.choice(cols); top=yb-h
            d.rect(x,top,w,h+4,c); d.rect(x+w-4,top,4,h+4,"#A85C41" if row else "#C08562"); d.rect(x-1,top-2,w+2,2,"#8C4A35" if row else "#B4775A")
            for a in range(x+4,x+w-7,8):
                for b in range(top+5,yb-6,11):
                    lit=d.r.random()<.35; k="#FFE3A1" if lit else "#7B4636" if row else "#A3694F"
                    d.rect(a+1,b,2,1,k); d.rect(a,b+1,4,5,k)
            x+=w+d.r.choice([0,0,7])
            if row and d.r.random()<.7: d.tree(x-2,166,d.r.randint(6,9),"#4F7A4C","#6D9A5E")
    d.rect(0,166,W,4,"#E9D3B4")
    return d.i
def dilijan():
    d=P(9); d.sky(["#9CC9D0","#CFE3D6","#F7EBC8"],90)
    d.ridge(70,16,"#9DBBA4","#B4CDB3",.8,.4); d.ridge(88,16,"#6F9B78","#85AE88",1,2)
    t=d.ridge(108,14,"#4B7D59",None,1.1,4)
    for x in range(-4,W,5): d.fir(x+d.r.randint(-2,2),t[max(0,min(W-1,x))]+6,d.r.randint(12,22),"#3C6B4C","#5A8F66")
    t=d.ridge(138,8,"#7FA857","#96BC68",.9,1)
    for x in (40,86,214,262,300):
        y=t[x]+14; d.rect(x,y-13,22,13,"#F2E4C9"); d.rect(x+16,y-13,6,13,"#D9C5A2")
        for i in range(8): d.rect(x-2+i,y-13-i,26-2*i,1,"#B4553D" if i<7 else "#8F3F2C")
        d.rect(x+4,y-9,4,4,"#FFD98A"); d.rect(x+11,y-8,4,8,"#7A4A33")
    for x in range(0,W,9):
        if d.r.random()<.6: d.tree(x,t[x]+20+d.r.randint(0,14),d.r.randint(4,8),"#3F7045","#5E9455")
    for x in range(120,205): 
        y=int(150+6*math.sin(x*.05)); d.rect(x,y,1,3,"#EAD9A9")
    return d.i
def sevan():
    d=P(2); d.sky(["#5E9DB8","#93C1CC","#D8E7DF","#FBE3BC"],78)
    d.ridge(74,12,"#8FA9AE","#A7BDBD",.9,2.2); d.ridge(82,7,"#7C9A93","#93AEA2",1.5,.6)
    cols=["#3E8AA6","#357C9A","#2C6D8C","#25607F","#1F5372"]
    for y in range(86,H):
        t=(y-86)/(H-86)*4
        for x in range(W): k=int(t); d.dot(x,y,cols[min(4,k+(1 if (t-k)*16>B[y%4][x%4] else 0))])
    for _ in range(170):
        y=d.r.randint(88,H-1); d.rect(d.r.randint(0,W),y,d.r.randint(3,5+(y-86)//6),1,d.r.choice(["#7DB7C8","#A9D3D8","#5FA2B8"]))
    for x in range(170,W):
        top=int(118-34*(1-math.exp(-(x-170)/60))+2*math.sin(x*.2))
        for y in range(top,131+int((x-170)*.13+3*math.sin((x-170)*.045))): d.dot(x,y,"#B99B5F" if (y-top)>5 and B[y%4][x%4]<6 else "#8FA45A" if y-top<6 else "#A58750")
    d.church(238,90,2,"#6F5A50","#574540","#4A3B38"); d.church(292,86,1,"#7A645A","#5F4C45","#4A3B38")
    d.rect(70,120,26,3,"#F4E6CB"); d.rect(73,123,20,2,"#A8552F"); 
    for i in range(22): d.rect(83,97+i,max(1,i//2),1,"#FFFFFF"); 
    d.rect(82,96,1,24,"#5B4034")
    return d.i
def valley():
    d=P(7); d.sky(["#5D7FA3","#A3A9B8","#F2C79B","#FBE2A8"],98)
    for a in range(-13,14):
        for b in range(-13,14):
            if a*a+b*b<=165: d.dot(268+a,74+b,"#FFF3CB")
    d.ararat(108,106,92,"#7D8DA6","#677892","#FFF7EA","#E3D6D3")
    d.ridge(106,4,"#A9A36B","#BDB57A",1.3,1)
    d.rect(0,112,W,H,"#B98B4B")
    for r in range(-26,27):
        for y in range(112,H):
            k=(y-108)/62; x=int(180+r*k*24); w=max(1,int(k*13))
            d.rect(x,y,w,1,"#5C8642" if (y//max(1,int(2+k*4)))%2 else "#7BA24F")
            if k>.45 and d.r.random()<.05: d.rect(x+1,y,2,2,"#6B1F3D")
    d.church(52,111,1,"#C98F62","#AA744C","#8B5638")
    return d.i
OUT = Path(__file__).resolve().parent.parent / "static" / "img" / "places"
for name, draw in {"practical": yerevan, "social": dilijan, "economic": sevan, "empowerment": valley}.items():
    draw().resize((W * 2, H * 2), Image.NEAREST).save(OUT / f"{name}.png", optimize=True)
