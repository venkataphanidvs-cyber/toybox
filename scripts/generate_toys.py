"""Generate three original ToyBox demo models. Standard-library Python only."""
import json, math, struct, zlib
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'public'/'models'

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def mul(a,s): return tuple(x*s for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    l=math.sqrt(dot(a,a))
    return mul(a,1/l) if l>1e-10 else (0,1,0)

class Model:
    def __init__(self):
        self.mats=[]; self.geo={}; self.texture=None
    def mat(self,name,color,metal=0,rough=.55,texture=False):
        p={'baseColorFactor':list(color)+[1],'metallicFactor':metal,'roughnessFactor':rough}
        if texture:p['baseColorTexture']={'index':0}
        self.mats.append({'name':name,'doubleSided':True,'pbrMetallicRoughness':p})
        i=len(self.mats)-1;self.geo[i]=[[],[],[]];return i
    def tri(self,m,a,b,c,n=None,uv=None):
        normal=cross(sub(b,a),sub(c,a))
        if dot(normal,normal)<1e-12:return
        p,ns,us=self.geo[m]
        for i,pt in enumerate((a,b,c)):
            p.extend(pt);ns.extend(n[i] if n else unit(normal));us.extend(uv[i] if uv else (0,0))
    def quad(self,m,a,b,c,d):
        self.tri(m,a,b,c);self.tri(m,a,c,d)
    def ell(self,m,c,r,axis=None,steps=20,rings=12):
        # Smooth sphere, optionally oriented with its local Y along a segment.
        ey=unit(axis or (0,1,0))
        ex=unit(cross(ey,(0,0,1) if abs(ey[2])<.9 else (1,0,0)))
        ez=unit(cross(ex,ey))
        def transform(v):return add(add(mul(ex,v[0]),mul(ey,v[1])),mul(ez,v[2]))
        def v(i,j):
            phi=math.pi*i/rings;theta=math.tau*j/steps
            d=(math.sin(phi)*math.cos(theta),math.cos(phi),math.sin(phi)*math.sin(theta))
            return add(c,transform(tuple(d[k]*r[k] for k in range(3)))),unit(transform(tuple(d[k]/r[k] for k in range(3))))
        def t(a,b,c):
            pts=[a[0],b[0],c[0]];ns=[a[1],b[1],c[1]]
            if dot(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])),ns[0])<0:pts[1],pts[2]=pts[2],pts[1];ns[1],ns[2]=ns[2],ns[1]
            self.tri(m,*pts,n=ns)
        for i in range(rings):
            for j in range(steps):
                a=v(i,j);b=v(i+1,j);c_=v(i+1,j+1);d=v(i,j+1)
                t(a,b,c_);t(a,c_,d)
    def capsule(self,m,a,b,r,stretch=1):
        delta=sub(b,a);length=math.sqrt(dot(delta,delta));self.ell(m,mul(add(a,b),.5),(r,length/2+r*.55,r*stretch),delta,16,10)
    def cylinder(self,m,a,b,r1,r2=None,steps=24):
        r2=r1 if r2 is None else r2;axis=unit(sub(b,a))
        x=unit(cross(axis,(0,0,1) if abs(axis[2])<.9 else (1,0,0)));z=unit(cross(axis,x))
        def pt(o,r,i):
            t=math.tau*i/steps;return add(o,add(mul(x,r*math.cos(t)),mul(z,r*math.sin(t))))
        for i in range(steps):
            j=(i+1)%steps;p=pt(a,r1,i);q=pt(a,r1,j);s=pt(b,r2,j);t=pt(b,r2,i)
            self.quad(m,p,q,s,t);self.tri(m,a,q,p);self.tri(m,b,t,s)
    def block(self,m,c,size,bevel=.08):
        x,y,z=size; b=min(bevel,x*.24,y*.24,z*.24)
        def ring(h,inset):
            w=x/2-inset;d=z/2-inset;k=min(b,w*.3,d*.3)
            return [add(c,(a,h,v)) for a,v in [(-w+k,-d),(w-k,-d),(w,-d+k),(w,d-k),(w-k,d),(-w+k,d),(-w,d-k),(-w,-d+k)]]
        rs=[ring(-y/2,b*.65),ring(-y/2+b,0),ring(y/2-b,0),ring(y/2,b*.65)]
        for a,r in zip(rs,rs[1:]):
            for i in range(8):self.quad(m,a[i],r[i],r[(i+1)%8],a[(i+1)%8])
        for i in range(1,7):self.tri(m,rs[0][0],rs[0][i],rs[0][i+1]);self.tri(m,rs[-1][0],rs[-1][i+1],rs[-1][i])
    def write(self,name):
        data=bytearray();views=[];accessors=[];primitives=[]
        def append(blob,target=None):
            data.extend(b'\0'*((-len(data))%4));st=len(data);data.extend(blob)
            v={'buffer':0,'byteOffset':st,'byteLength':len(blob)}
            if target:v['target']=target
            views.append(v);return len(views)-1
        def acc(values,kind,position=False):
            n=3 if kind=='VEC3' else 2
            ai={'bufferView':append(struct.pack('<'+'f'*len(values),*values),34962),'componentType':5126,'count':len(values)//n,'type':kind}
            if position:
                ai['min']=[min(values[i::n]) for i in range(n)];ai['max']=[max(values[i::n]) for i in range(n)]
            accessors.append(ai);return len(accessors)-1
        for m,(p,n,uv) in self.geo.items():
            if not p:continue
            attrs={'POSITION':acc(p,'VEC3',True),'NORMAL':acc(n,'VEC3')}
            if 'baseColorTexture' in self.mats[m]['pbrMetallicRoughness']:attrs['TEXCOORD_0']=acc(uv,'VEC2')
            primitives.append({'attributes':attrs,'material':m,'mode':4})
        out={'asset':{'version':'2.0','generator':'ToyBox original models'},'scene':0,'scenes':[{'nodes':[0]}],
            'nodes':[{'mesh':0,'name':name}],'meshes':[{'primitives':primitives}],
            'materials':self.mats,'bufferViews':views,'accessors':accessors}
        if self.texture:
            out['images']=[{'bufferView':append(self.texture),'mimeType':'image/png'}]
            out['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]
            out['textures']=[{'source':0,'sampler':0}]
        data.extend(b'\0'*((-len(data))%4));out['buffers']=[{'byteLength':len(data)}]
        j=json.dumps(out,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
        glb=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data
        OUT.mkdir(parents=True,exist_ok=True);path=OUT/(name+'.glb');path.write_bytes(glb)
        print(f'{path.name}: {len(glb):,} bytes; {sum(len(g[0])//9 for g in self.geo.values()):,} triangles')

def dinosaur():
    d=Model();green=d.mat('Leaf green',(.13,.62,.18),rough=.45);light=d.mat('Belly lime',(.63,.83,.17));dark=d.mat('Forest green',(.055,.31,.13));white=d.mat('Ivory',(.98,.94,.81));black=d.mat('Eyes and mouth',(.025,.04,.035));amber=d.mat('Amber eyes',(.98,.68,.10));pink=d.mat('Tongue',(.86,.28,.24))
    d.ell(green,(0,1.43,-.18),(.76,.92,1.06))
    d.ell(light,(0,1.43,.49),(.54,.76,.48))
    d.capsule(green,(0,1.9,.25),(0,2.5,.67),.54)
    d.ell(green,(0,2.68,.83),(.68,.61,.76))
    d.ell(green,(0,2.55,1.46),(.61,.36,.7))
    d.ell(black,(0,2.32,1.43),(.49,.15,.62))
    d.ell(green,(0,2.18,1.35),(.53,.18,.65))
    d.ell(pink,(0,2.31,1.66),(.24,.045,.30))
    for side in (-1,1):
        d.ell(dark,(side*.54,2.89,1.11),(.25,.25,.23))
        d.ell(white,(side*.61,2.88,1.16),(.20,.2,.18))
        d.ell(amber,(side*.75,2.87,1.19),(.065,.14,.13))
        d.ell(black,(side*.79,2.87,1.23),(.036,.085,.065))
        d.ell(white,(side*.811,2.91,1.25),(.019,.035,.028))
        d.ell(dark,(side*.26,2.67,1.99),(.092,.065,.05))
        for j in range(5):
            z=1.22+j*.15
            x=side*(.44-(j/4)*.12)
            d.cylinder(white,(x,2.405,z),(x,2.29,z+.015),.055,.008,9)
        hip=(side*.51,1.33,-.2);knee=(side*.63,.71,.02);ankle=(side*.63,.19,-.12)
        d.capsule(green,hip,knee,.37);d.capsule(dark,knee,ankle,.24)
        d.ell(green,(side*.63,.19,.23),(.38,.22,.52))
        for i in (-1,0,1):d.ell(white,(side*.63+i*.19,.14,.65),(.081,.082,.16))
        shoulder=(side*.46,1.97,.68);elbow=(side*.65,1.65,.98);hand=(side*.61,1.62,1.26)
        d.capsule(green,shoulder,elbow,.16);d.capsule(green,elbow,hand,.12)
        for i in (-1,1):d.cylinder(white,(hand[0]+i*.075,hand[1],hand[2]),(hand[0]+i*.075,hand[1]-.06,hand[2]+.18),.047,.008,9)
    tail=[((0,1.33,-.88),.47),((0,1.16,-1.48),.36),((.12,.85,-2.0),.26),((.34,.61,-2.56),.18),((.65,.55,-3.0),.09),((.80,.67,-3.3),.015)]
    for (a,r),(b,r2) in zip(tail,tail[1:]):
        d.cylinder(green,a,b,r,r2,24);d.ell(green,b,(r2,r2,r2),steps=12,rings=8)
    for y,z,r in [(2.29,-.23,.14),(2.18,-.69,.16),(1.93,-1.13,.14),(1.55,-1.60,.12),(1.15,-2.12,.10)]:
        d.cylinder(dark,(0,y,z),(0,y+.22,z-.06),r,.025,8)
    d.write('dinosaur-explorer')

def robot():
    r=Model();shell=r.mat('Lilac metal',(.48,.43,.81),.28,.35);panel=r.mat('Midnight navy',(.034,.06,.13),.32,.27);chrome=r.mat('Silver joints',(.63,.73,.83),.7,.25);cyan=r.mat('Aqua LEDs',(.07,.92,.94),.15,.22);orange=r.mat('Safety orange',(.94,.39,.04),.2,.32);white=r.mat('Pearl casing',(.89,.92,.98),.25,.35);red=r.mat('Red control',(.8,.08,.095),.1,.35)
    r.block(shell,(0,1.38,0),(1.34,1.19,.81),.15)
    r.block(panel,(0,1.39,.425),(1.03,.83,.10),.10)
    r.block(chrome,(0,1.55,.49),(.72,.31,.055),.04)
    for i in range(4):r.block(cyan,(-.25+i*.16,1.55,.53),(.071,.17,.045),.015)
    for i,m in enumerate((orange,red,cyan)):r.cylinder(m,(-.27+i*.27,1.15,.48),(-.27+i*.27,1.15,.55),.077,steps=16)
    for x in (-.548,.548):
        for y in (1.02,1.75):r.cylinder(chrome,(x,y,.39),(x,y,.465),.055,steps=12)
    r.cylinder(chrome,(0,1.94,0),(0,2.12,0),.26)
    r.block(white,(0,2.47,.01),(1.52,.89,.94),.14)
    r.block(panel,(0,2.48,.49),(1.23,.64,.085),.10)
    for side in (-1,1):
        r.block(cyan,(side*.33,2.57,.56),(.27,.23,.06),.06)
        r.cylinder(orange,(side*.745,2.48,0),(side*.89,2.48,0),.21,steps=24)
        r.cylinder(chrome,(side*.89,2.48,0),(side*.95,2.48,0),.11,steps=16)
        r.ell(chrome,(side*.78,1.72,0),(.25,.25,.25))
        r.block(shell,(side*1.04,1.46,0),(.35,.62,.38),.09)
        r.ell(chrome,(side*1.10,1.12,.08),(.18,.18,.18))
        r.block(white,(side*1.10,.86,.14),(.34,.42,.36),.08)
        r.block(orange,(side*1.10,.60,.15),(.36,.16,.38),.04)
        for xo in (-.125,.125):r.block(panel,(side*1.10+xo,.43,.15),(.10,.26,.20),.035)
        r.ell(chrome,(side*.35,.76,.01),(.22,.22,.22))
        r.block(shell,(side*.35,.50,0),(.43,.48,.46),.08)
        r.block(orange,(side*.36,.16,.16),(.59,.30,.82),.09)
        r.block(panel,(side*.36,.055,.16),(.62,.11,.83),.04)
        r.block(cyan,(side*.36,.25,.51),(.28,.08,.10),.02)
    for i in range(5):r.block(cyan,(-.18+i*.09,2.31,.55),(.053,.05,.025),.01)
    r.cylinder(chrome,(0,2.9,0),(0,3.20,0),.055,steps=20)
    r.ell(orange,(0,3.22,0),(.13,.13,.13))
    r.write('build-your-robot')

def in_poly(x,y,poly):
    inside=False
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:inside=not inside
    return inside
def png_texture():
    # Original simplified atlas illustration in a blue ocean. No external images.
    W,H=640,400
    lands=[
      ([(.07,.24),(.12,.10),(.22,.08),(.29,.13),(.34,.24),(.29,.32),(.22,.33),(.19,.44),(.15,.37),(.10,.33)],(121,190,88)),
      ([(.21,.34),(.29,.39),(.33,.53),(.30,.65),(.29,.76),(.24,.85),(.21,.71),(.20,.56)],(240,191,74)),
      ([(.43,.23),(.47,.14),(.53,.13),(.57,.23),(.53,.34),(.48,.35),(.43,.30)],(239,144,65)),
      ([(.44,.36),(.53,.33),(.60,.37),(.61,.48),(.57,.59),(.52,.74),(.46,.64),(.43,.49)],(116,189,89)),
      ([(.54,.16),(.64,.10),(.83,.13),(.94,.25),(.88,.35),(.80,.35),(.75,.48),(.69,.42),(.61,.36),(.55,.30)],(234,169,73)),
      ([(.73,.48),(.80,.55),(.85,.59),(.82,.63),(.75,.57)],(136,200,111)),
      ([(.79,.62),(.91,.63),(.95,.73),(.91,.84),(.80,.82),(.76,.73)],(245,146,89)),
      ([(.33,.08),(.40,.06),(.42,.16),(.37,.23),(.33,.16)],(190,221,187)),
      ([(.03,.93),(.19,.88),(.35,.92),(.54,.90),(.72,.92),(.95,.89),(.99,.98),(.02,.98)],(209,231,224))
    ]
    raw=bytearray()
    for iy in range(H):
        raw.append(0)
        for ix in range(W):
            x=ix/(W-1);y=iy/(H-1);col=(37+int(y*11),119+int(y*18),174+int(y*13))
            if ix%80<2 or iy%66<2:col=(55,142,188)
            for poly,rgb in lands:
                if in_poly(x,y,poly):col=rgb;break
            # Tiny compass in lower-left corner.
            cx=x-.10;cy=y-.74
            if abs(cx)<.006 and abs(cy)<.06 or abs(cy)<.006 and abs(cx)<.045:col=(244,235,195)
            if abs(cx)+abs(cy)*.73<.027:col=(249,223,151)
            raw.extend(col)
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')

def triangulate(poly):
    # Ear clipping for the concave jigsaw outline in x/z space.
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
    sign=1 if area>0 else -1
    def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    ids=list(range(len(poly)));faces=[]
    while len(ids)>3:
        found=False
        for k,i in enumerate(ids):
            a=ids[k-1];b=ids[(k+1)%len(ids)]
            A,B,C=poly[a],poly[i],poly[b]
            if sign*orient(A,B,C)<=1e-8:continue
            if any(sign*orient(A,B,poly[j])>=-1e-8 and sign*orient(B,C,poly[j])>=-1e-8 and sign*orient(C,A,poly[j])>=-1e-8 for j in ids if j not in (a,i,b)):continue
            faces.append((a,i,b));ids.pop(k);found=True;break
        if not found:raise ValueError('Could not triangulate puzzle outline')
    faces.append(tuple(ids));return faces

def puzzle():
    p=Model();wood=p.mat('Honey wood',(.78,.49,.20),rough=.61);base=p.mat('Navy tray',(.06,.19,.31),rough=.72);side=p.mat('Puzzle cardboard',(.22,.43,.55),rough=.72);top=p.mat('Atlas artwork',(1,1,1),rough=.45,texture=True);p.texture=png_texture()
    cols,rows=5,3;w,h=4.65,2.85;dx,dz=w/cols,h/rows
    p.block(wood,(0,.115,0),(5.03,.23,3.24),.1)
    p.block(base,(0,.245,0),(4.81,.075,3.01),.03)
    # Each shared edge's sign is complementary on adjacent pieces.
    def edge(a,b,sgn):
        vx=b[0]-a[0];vz=b[1]-a[1];length=math.hypot(vx,vz);nx=vz/length;nz=-vx/length
        ts=[0,.28,.34,.36,.39,.43,.50,.57,.61,.64,.66,.72]
        def bulge(t):
            if not sgn or t<=.34 or t>=.66:return 0
            q=(t-.34)/.32
            return sgn*.22*(math.sin(math.pi*q)**.8)
        return [(a[0]+t*vx+nx*bulge(t),a[1]+t*vz+nz*bulge(t)) for t in ts]
    for row in range(rows):
        for col in range(cols):
            x=-w/2+col*dx;z=-h/2+row*dz
            corners=[(x,z),(x+dx,z),(x+dx,z+dz),(x,z+dz)]
            right=lambda c,r:1 if (c+r)%2==0 else -1
            lower=lambda c,r:1 if (c*2+r)%2==0 else -1
            signs=[0 if row==0 else -lower(col,row-1),0 if col==cols-1 else right(col,row),
                   0 if row==rows-1 else lower(col,row),0 if col==0 else -right(col-1,row)]
            poly=[]
            for i in range(4):poly.extend(edge(corners[i],corners[(i+1)%4],signs[i]))
            # Shrink slightly around each center to create realistic seams.
            cx=x+dx/2;cz=z+dz/2
            poly=[(cx+(a-cx)*.975,cz+(b-cz)*.975) for a,b in poly]
            ov=(0,0,0)
            if (row,col)==(2,4):ov=(.29,.02,.83)
            def pos(i,y):return (poly[i][0]+ov[0],y+ov[1],poly[i][1]+ov[2])
            def uv(i):return ((poly[i][0]+w/2)/w,(poly[i][1]+h/2)/h)
            for a,b,c in triangulate(poly):
                p.tri(top,pos(a,.405),pos(c,.405),pos(b,.405),n=[(0,1,0)]*3,uv=[uv(a),uv(c),uv(b)])
                p.tri(side,pos(a,.284),pos(b,.284),pos(c,.284))
            for i in range(len(poly)):
                j=(i+1)%len(poly);p.quad(side,pos(i,.284),pos(j,.284),pos(j,.405),pos(i,.405))
    p.write('world-explorer-puzzle')

if __name__=='__main__':
    dinosaur();robot();puzzle()
