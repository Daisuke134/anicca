"""Anicca app icon 案A (Duolingo-style green field, close-up character). Pure vector redraw, no raster upscaling.
Usage: python3 gen_icon_A.py OUT_DIR   -> writes master icon-1024.png and all AppIcon sizes (opaque RGB, no alpha)."""
import sys, math, os
from PIL import Image, ImageDraw
SS = 4                      # supersample factor for the 1024 master
N = 1024*SS
K = 1.2*1024/620          # big face: reads at home-screen size (Duolingo does the same)
CX, CY = 512, 535
OX, OY = (512-201)*1024/620, (535-139)*1024/620
WHITE=(255,255,255,255); INK=(60,63,76,255); LEAF=(255,122,92,255)
def P(x,y): return ((OX+(x-CX)*K)*SS, (OY+(y-CY)*K)*SS)
def ell(d,cx,cy,rx,ry,fill,rot=0):
    pts=[]
    for i in range(240):
        t=2*math.pi*i/240; x=rx*math.cos(t); y=ry*math.sin(t)
        a=math.radians(rot); xr=x*math.cos(a)-y*math.sin(a); yr=x*math.sin(a)+y*math.cos(a)
        pts.append(P(cx+xr,cy+yr))
    d.polygon(pts,fill=fill)
def rrect(d,x0,y0,x1,y1,r,fill):
    (a,b),(c,e)=P(x0,y0),P(x1,y1); d.rounded_rectangle([a,b,c,e],r*K*SS,fill=fill)
def bg():
    g=Image.new('RGB',(N,N)); px=g.load(); top=(119,200,1); bot=(88,170,0)
    # vertical gradient, bottom a touch deeper green
    d=ImageDraw.Draw(g)
    for y in range(N):
        t=y/N; d.line([(0,y),(N,y)],fill=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3)))
    return g.convert('RGBA')
def master():
    im=bg(); d=ImageDraw.Draw(im)
    # soft ground shadow
    sh=Image.new('RGBA',(N,N),(0,0,0,0)); sd=ImageDraw.Draw(sh)
    x0,y0=P(CX-150,845); x1,y1=P(CX+150,880); sd.ellipse([x0,y0,x1,y1],fill=(0,70,0,70))
    from PIL import ImageFilter
    sh=sh.filter(ImageFilter.GaussianBlur(14*SS)); im=Image.alpha_composite(im,sh); d=ImageDraw.Draw(im)
    # arms, feet, body, head
    ell(d,312,652,33,68,WHITE,rot=12); ell(d,712,652,33,68,WHITE,rot=-12)
    ell(d,412,818,55,32,WHITE); ell(d,612,818,55,32,WHITE)
    rrect(d,338,585,686,822,70,WHITE)
    ell(d,512,495,193,182,WHITE)
    # eyes (half discs) and smile
    for ex in (434,590):
        x0,y0=P(ex-33,536); x1,y1=P(ex+33,602); d.pieslice([x0,y0,x1,y1],0,180,fill=INK)
    smile=[P(512+34*math.cos(math.radians(a)),582+20*math.sin(math.radians(a))) for a in range(10,171,5)]
    d.line(smile,fill=INK,width=int(7*K*SS),joint='curve')
    for sx in (478,546):
        (a,b)=P(sx,581); r=7*K*SS; d.ellipse([a-r,b-r,a+r,b+r],fill=INK)
    # sprout
    rrect(d,506,292,518,334,5,INK)
    ell(d,464,258,52,25,LEAF,rot=28); ell(d,560,258,52,25,LEAF,rot=-28)
    return im.resize((1024,1024),Image.LANCZOS).convert('RGB')
SIZES={'icon-1024.png':1024,'icon-20-ipad.png':20,'icon-20@2x.png':40,'icon-20@3x.png':60,'icon-29.png':29,'icon-29@2x.png':58,'icon-29@3x.png':87,
'icon-40-ipad.png':40,'icon-40@2x.png':80,'icon-40@3x.png':120,'icon-60@2x.png':120,'icon-60@3x.png':180,'icon-76.png':76,'icon-76@2x.png':152,'icon-83.5@2x.png':167}
if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True); m=master()
    for n,s in SIZES.items(): (m if s==1024 else m.resize((s,s),Image.LANCZOS)).save(os.path.join(out,n))
    print('wrote',len(SIZES),'files to',out)
