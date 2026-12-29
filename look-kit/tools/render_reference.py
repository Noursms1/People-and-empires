import json, math, zlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, S = 1440, 1080, 2
INK=(38,32,26); MUTED=(96,88,74); WHITE=(255,255,255)
PLAYER=(47,107,79); ENEMY=(150,52,52); NEUTRAL=(120,128,138)
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FONT_B="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def merc(lon, lat):
    return ((lon+180)/360.0, (1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2.0)

MAP_TOP, MAP_BOT = 86, 996

def bbox_for(lon_c, lat_c, lon_span):
    x0,_=merc(lon_c-lon_span/2,lat_c); x1,_=merc(lon_c+lon_span/2,lat_c)
    dx=x1-x0; dy=dx*(MAP_BOT-MAP_TOP)/W; _,yc=merc(lon_c,lat_c)
    inv=lambda y: math.degrees(math.atan(math.sinh(math.pi*(1-2*y))))
    return (lon_c-lon_span/2, inv(yc+dy/2), lon_c+lon_span/2, inv(yc-dy/2))

def make_proj(bbox):
    x0,y0=merc(bbox[0],bbox[3]); x1,y1=merc(bbox[2],bbox[1])
    def p(lon,lat,scale=S):
        x,y=merc(lon,lat)
        return ((x-x0)/(x1-x0)*W*scale,
                MAP_TOP*scale + (y-y0)/(y1-y0)*(MAP_BOT-MAP_TOP)*scale)
    return p

# ---------- geometry ----------
def load_provinces():
    gj=json.load(open('/tmp/ne/ne_10m_admin_1.geojson'))
    out=[]
    for f in gj['features']:
        p=f['properties']
        if (p.get('admin') or p.get('ADMIN') or '')!='Egypt': continue
        name=p.get('name') or p.get('NAME') or '?'
        geom=f['geometry']
        rings=[]
        if geom['type']=='Polygon': rings=[geom['coordinates'][0]]
        elif geom['type']=='MultiPolygon': rings=[poly[0] for poly in geom['coordinates']]
        out.append((name,rings))
    return out

def centroid(rings):
    best=max(rings,key=lambda r:len(r))
    xs=[p[0] for p in best]; ys=[p[1] for p in best]
    return sum(xs)/len(xs), sum(ys)/len(ys)

def owner(name, lon, lat):
    if lon >= 32.35: return 'enemy'
    if lon < 32.35 and lat > 29.6: return 'player'
    return 'neutral'

COL={'player':PLAYER,'enemy':ENEMY,'neutral':NEUTRAL}

# ---------- icons (ours) ----------
def tank(d,x,y,s,col):
    d.rounded_rectangle([x-s*1.0,y-s*0.42,x+s*1.0,y+s*0.42],radius=s*0.16,fill=col,outline=WHITE,width=max(1,S))
    d.line([x+s*0.35,y,x+s*1.35,y],fill=col,width=int(s*0.30))
    d.ellipse([x-s*0.34,y-s*0.30,x+s*0.10,y+s*0.30],fill=col,outline=WHITE,width=max(1,S))
    d.line([x-s*0.85,y+s*0.42,x+s*0.85,y+s*0.42],fill=(30,26,22),width=int(s*0.22))

def ship(d,x,y,s,col):
    d.polygon([(x-s*1.1,y+s*0.15),(x+s*1.15,y+s*0.15),(x+s*0.75,y+s*0.62),(x-s*0.8,y+s*0.62)],fill=col,outline=WHITE)
    d.rectangle([x-s*0.45,y-s*0.35,x+s*0.05,y+s*0.15],fill=col,outline=WHITE)
    d.line([x+s*0.15,y-s*0.55,x+s*0.15,y+s*0.15],fill=col,width=int(s*0.16))

def plane(d,x,y,s,col):
    d.polygon([(x,y-s*0.95),(x+s*0.26,y-s*0.15),(x+s*1.15,y+s*0.35),(x+s*0.28,y+s*0.30),
               (x+s*0.16,y+s*0.85),(x-s*0.16,y+s*0.85),(x-s*0.28,y+s*0.30),
               (x-s*1.15,y+s*0.35),(x-s*0.26,y-s*0.15)],fill=col,outline=WHITE)

def flag(d,x,y,s,col):
    d.line([x,y,x,y-s*1.5],fill=(40,36,30),width=max(1,int(s*0.18)))
    d.polygon([(x,y-s*1.5),(x+s*1.05,y-s*1.15),(x,y-s*0.8)],fill=col,outline=WHITE)

def chip(d,x,y,r,col,count=None,font=None):
    d.ellipse([x-r,y-r,x+r,y+r],fill=col,outline=WHITE,width=max(2,int(S*1.2)))
    if count is not None and font:
        t=str(count); tw=d.textlength(t,font=font)
        d.text((x-tw/2,y-r*0.62),t,font=font,fill=WHITE)

def arrow(d,pts,col,width=3,dash=10):
    for i in range(len(pts)-1):
        (x0,y0),(x1,y1)=pts[i],pts[i+1]
        L=math.hypot(x1-x0,y1-y0); n=max(1,int(L//(dash*2)))
        for k in range(n):
            a=k/n; b=min(1,(k+0.55)/n)
            d.line([x0+(x1-x0)*a,y0+(y1-y0)*a,x0+(x1-x0)*b,y0+(y1-y0)*b],fill=col,width=width)
    (x0,y0),(x1,y1)=pts[-2],pts[-1]
    ang=math.atan2(y1-y0,x1-x0); L=14*S
    d.polygon([(x1,y1),(x1-L*math.cos(ang-0.4),y1-L*math.sin(ang-0.4)),
               (x1-L*math.cos(ang+0.4),y1-L*math.sin(ang+0.4))],fill=col)

def curve(d,p,a,b,col,bend=0.25,width=3):
    (x0,y0),(x1,y1)=p(*a),p(*b)
    mx,my=(x0+x1)/2,(y0+y1)/2
    dx,dy=x1-x0,y1-y0
    cx,cy=mx-dy*bend,my+dx*bend
    pts=[]
    for i in range(31):
        t=i/30
        pts.append(((1-t)**2*x0+2*(1-t)*t*cx+t*t*x1,(1-t)**2*y0+2*(1-t)*t*cy+t*t*y1))
    arrow(d,pts,col,width=width)

# ---------- render ----------
def render(view, base, bbox, zoom_scale, caption, footer, out):
    img=Image.new('RGB',(W*S,H*S),(250,248,244))
    band=Image.open(base).convert('RGB').resize((W*S,(MAP_BOT-MAP_TOP)*S),Image.LANCZOS)
    img.paste(band,(0,MAP_TOP*S))
    img=Image.blend(img,img.filter(ImageFilter.SMOOTH),0.15)
    p=make_proj(bbox)
    provs=load_provinces()

    overlay=Image.new('RGBA',(W*S,H*S),(0,0,0,0)); od=ImageDraw.Draw(overlay)
    for name,rings in provs:
        lon,lat=centroid(rings); own=owner(name,lon,lat); col=COL[own]
        for r in rings:
            pts=[p(x,y) for x,y in r]
            if len(pts)>2: od.polygon(pts,fill=col+(120,))
    img=Image.alpha_composite(img.convert('RGBA'),overlay).convert('RGB')
    d=ImageDraw.Draw(img)

    for name,rings in provs:
        for r in rings:
            pts=[p(x,y) for x,y in r]
            if len(pts)>2: d.line(pts+[pts[0]],fill=(255,255,255),width=max(1,int(S*0.9)),joint='curve')

    # province names
    f_name=ImageFont.truetype(FONT,9*S); boxes=[]
    UNIT_PX=[p(lon,lat) for _,lon,lat,_,_ in [('a',29.92,31.20,'p',1),('a',32.30,31.26,'p',1),('a',31.24,30.05,'p',1),
             ('a',29.95,31.36,'p',1),('a',32.27,30.60,'e',1),('a',32.55,29.97,'e',1)]]
    for name,rings in provs:
        lon,lat=centroid(rings); x,y=p(lon,lat)
        if not (0<=x<W*S and 0<=y<H*S): continue
        tw=d.textlength(name,font=f_name)
        box=(x-tw/2-2*S,y-4*S,x+tw/2+2*S,y+10*S)
        if any(not(box[2]<b[0] or box[0]>b[2] or box[3]<b[1] or box[1]>b[3]) for b in boxes): continue
        if any(math.hypot(x-ux,y-uy) < 46*S for ux,uy in UNIT_PX): continue
        boxes.append(box)
        d.text((x-tw/2,y-4*S),name,font=f_name,fill=(255,255,255))
        d.text((x-tw/2,y-4*S),name,font=f_name,fill=(20,18,16))
        d.text((x-tw/2-1*S,y-4*S),name,font=f_name,fill=(255,255,255))

    # units
    r=16*S*zoom_scale
    f_cnt=ImageFont.truetype(FONT_B,int(15*S*zoom_scale))
    f_lab=ImageFont.truetype(FONT_B,int(10*S*zoom_scale))
    units=[('armour',29.92,31.20,'player',12),('armour',32.30,31.26,'player',5),
           ('armour',31.24,30.05,'player',3),('naval',29.95,31.36,'player',None),
           ('armour',32.27,30.60,'enemy',8),('air',32.55,29.97,'enemy',6)]
    for kind,lon,lat,own,n in units:
        x,y=p(lon,lat); col=COL[own]
        if kind=='naval': chip(d,x,y,r*0.9,col); ship(d,x,y,r*0.85,col)
        elif kind=='air': chip(d,x,y,r*0.9,col); plane(d,x,y,r*0.85,col)
        else: chip(d,x,y,r,col,n,f_cnt); tank(d,x,y,r*0.8,col)
        if n: d.text((x+r*0.55,y+r*0.55),str(n),font=f_cnt,fill=WHITE)

    flag(d,*p(31.24,30.05),r*1.0,PLAYER)
    flag(d,*p(32.27,30.60),r*1.0,ENEMY)
    curve(d,p,(29.92,31.20),(32.30,31.26),PLAYER,width=int(2.6*S))
    curve(d,p,(32.27,30.60),(31.24,30.05),ENEMY,width=int(2.6*S),bend=-0.2)

    # header
    f_title=ImageFont.truetype(FONT_B,21*S); f_sub=ImageFont.truetype(FONT,11*S)
    d.rectangle([0,0,W*S,86*S],fill=(255,255,255))
    d.text((34*S,14*S),caption[0],font=f_title,fill=INK)
    for i,line in enumerate(caption[1:]):
        d.text((34*S,(44+i*17)*S),line,font=f_sub,fill=MUTED)
    d.line([0,86*S,W*S,86*S],fill=(200,192,178),width=S)

    # legend
    ly=H*S-84*S
    d.rectangle([0,ly,W*S,H*S],fill=(255,255,255))
    d.line([0,ly,W*S,ly],fill=(200,192,178),width=S)
    x=34*S; cy=ly+26*S
    for col,lab in ((PLAYER,'ours'),(ENEMY,'theirs'),(NEUTRAL,'neutral')):
        d.rectangle([x,cy-8*S,x+16*S,cy+8*S],fill=col,outline=(90,84,72))
        d.text((x+24*S,cy-7*S),lab,font=f_sub,fill=INK); x+=24*S+d.textlength(lab,font=f_sub)+26*S
    for fn,lab in ((tank,'armour'),(ship,'naval'),(plane,'air')):
        fn(d,x+11*S,cy,9*S,(70,66,60)); d.text((x+27*S,cy-7*S),lab,font=f_sub,fill=INK)
        x+=27*S+d.textlength(lab,font=f_sub)+24*S
    d.text((34*S,ly+50*S),footer,font=f_sub,fill=MUTED)

    img.resize((W,H),Image.LANCZOS).save(out)
    print(out)

if __name__=='__main__':
    b1=bbox_for(30.6,26.85,18.0); b2=bbox_for(31.1,30.2,3.9)
    render('v1','/tmp/look/base1.png',b1,1.0,
      ("OUR MAP, THEIR LOOK — preview render, not the game",
       "base: NASA Blue Marble Next Generation, public domain, via NASA GIBS · provinces: Natural Earth 1:10m admin-1, public domain",
       "units, flags, arrows: drawn by us, no third-party art · provinces coloured by owner the way theirs reads"),
      "ZOOM 1 of 2 — Egypt in frame · 545 m per pixel · province borders drawn over the imagery",
      '/tmp/look/look1.png')
    if False: render('v2','/tmp/look/base2.png',b2,1.35,
      ("OUR MAP, THEIR LOOK — same place, closer",
       "base: NASA MODIS Terra true colour, median of 6 dates Jun–Sep 2026, public domain, via NASA GIBS · 264 m per pixel",
       "provinces: Natural Earth 1:10m admin-1, public domain · units, flags, arrows: drawn by us"),
      "ZOOM 2 of 2 — the Delta and Cairo · 264 m per pixel, frame is 1.01× the imagery · detail is real, not scaled",
      '/tmp/look/look2.png')
