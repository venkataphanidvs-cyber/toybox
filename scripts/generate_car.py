"""Generate the original, low-poly ToyBox racing car in binary glTF format."""
import math, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public' / 'models' / 'turbo-racing-car.glb'
materials = [
    ('Racing red', [0.76,0.025,0.035,1], .4,.26),
    ('Rubber', [.017,.019,.023,1], .02,.83),
    ('Graphite', [.045,.053,.068,1], .5,.34),
    ('Polished silver', [.56,.64,.73,1], .82,.22),
    ('Pearl white', [.92,.94,.98,1], .22,.3),
    ('Tinted canopy', [.035,.12,.2,1], .62,.18),
    ('Headlights', [.82,.94,1,1], .12,.15),
    ('Tail lights', [.95,.055,.04,1], .25,.18),
]
meshes = {i:([],[]) for i in range(len(materials))}
def tri(mat,a,b,c):
    u=[b[i]-a[i] for i in range(3)]
    v=[c[i]-a[i] for i in range(3)]
    n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
    size=math.sqrt(sum(x*x for x in n))
    if size<1e-9: return
    n=[x/size for x in n]
    p,ns=meshes[mat]
    for q in (a,b,c): p.extend(q);ns.extend(n)
def quad(mat,a,b,c,d):
    tri(mat,a,b,c);tri(mat,a,c,d)
def box(mat,x1,y1,z1,x2,y2,z2):
    a=(x1,y1,z1);b=(x2,y1,z1);c=(x2,y2,z1);d=(x1,y2,z1)
    e=(x1,y1,z2);f=(x2,y1,z2);g=(x2,y2,z2);h=(x1,y2,z2)
    for face in [(a,d,c,b),(e,f,g,h),(a,e,h,d),(b,c,g,f),(a,b,f,e),(d,h,g,c)]:
        quad(mat,*face)
def loft(mat,sections):
    # Each cross-section: z, width half, bottom, shoulder, top.
    rings=[]
    for z,w,lo,sh,hi in sections:
        ring=[(0,hi,z),(.72*w,hi-.035,z),(w,sh,z),(.96*w,lo+.09,z),
              (.7*w,lo,z),(0,lo,z),(-.7*w,lo,z),(-.96*w,lo+.09,z),
              (-w,sh,z),(-.72*w,hi-.035,z)]
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):
            j=(i+1)%len(a);quad(mat,a[i],b[i],b[j],a[j])
    for ring,rev in [(rings[0],False),(rings[-1],True)]:
        for i in range(1,len(ring)-1):
            if rev:tri(mat,ring[0],ring[i+1],ring[i])
            else:tri(mat,ring[0],ring[i],ring[i+1])
def wheel(mat,x,y,z,profile,n=36):
    for (a,r1),(b,r2) in zip(profile,profile[1:]):
        for i in range(n):
            t1=2*math.pi*i/n;t2=2*math.pi*(i+1)/n
            q=lambda d,r,t:(x+d,y+r*math.cos(t),z+r*math.sin(t))
            quad(mat,q(a,r1,t1),q(a,r1,t2),q(b,r2,t2),q(b,r2,t1))
def disc(mat,x,y,z,depth,radius,n=36):
    wheel(mat,x,y,z,[(-depth/2,0),(-depth/2,radius),(depth/2,radius),(depth/2,0)],n)

# Chassis, sculpted body and dark aerodynamic details.
body=[(-2.26,.8,.43,.72,.91),(-1.95,.96,.4,.84,1.03),(-1.34,1.03,.4,.92,1.07),
      (-.56,.88,.39,.77,.96),(.62,.9,.38,.72,.87),(1.35,1.02,.39,.69,.78),
      (1.98,.9,.39,.51,.64),(2.25,.7,.43,.48,.56)]
loft(0,body)
loft(2,[(-2.29,.84,.27,.38,.46),(-1.75,.99,.29,.4,.45),(1.8,1,.26,.37,.44),(2.3,.74,.26,.37,.43)])
loft(2,[(-1.19,.69,.97,1.04,1.08),(-.9,.64,1.02,1.13,1.38),(-.42,.63,1.02,1.22,1.57),
        (.02,.59,.93,1.18,1.5),(.45,.58,.85,1.03,1.18),(.82,.55,.83,.88,.93)])
loft(5,[(-1.14,.61,1.04,1.09,1.11),(-.87,.58,1.1,1.25,1.4),(-.42,.56,1.12,1.27,1.57),
        (.01,.53,1.04,1.25,1.51),(.44,.53,.92,1.06,1.19),(.76,.5,.87,.9,.94)])
# Roof cap, roll trim and spoiler.
loft(0,[(-.74,.42,1.4,1.45,1.49),(-.42,.44,1.53,1.55,1.61),(-.05,.39,1.45,1.5,1.55)])
for x in (-.58,.46):
    box(2,x,.9,-2.04,x+.12,1.34,-1.87)
box(0,-1.01,1.30,-2.16,1.01,1.43,-1.84)
for x in (-1.02,.96): box(2,x,1.27,-2.18,x+.06,1.54,-1.81)
# White twin stripes on hood and rear deck.
for (z,w,lo,sh,h),(z2,w2,lo2,sh2,h2) in zip(body,body[1:]):
    if z>=.62 or z2<=-1.34:
        for x in (-.22,.08):
            quad(4,(x,h+.013,z),(x,h2+.013,z2),(x+.14,h2+.013,z2),(x+.14,h+.013,z))
# Wheels, inset rims, hub caps, and side skirts.
for side in (-1,1):
    for z in (-1.36,1.37):
        x=side*1.01;y=.48
        wheel(1,x,y,z,[(-.19,.37),(-.15,.46),(-.10,.48),(.1,.48),(.15,.46),(.19,.37)])
        outer=x+side*.192
        disc(2,outer,y,z,.043,.36)
        disc(3,outer+side*.026,y,z,.023,.30)
        disc(2,outer+side*.042,y,z,.016,.225)
        disc(3,outer+side*.053,y,z,.023,.092)
        # Five silver spokes on the outer face.
        for i in range(5):
            t=i*math.tau/5
            p=lambda r,a:(outer+side*.057,y+r*math.cos(a),z+r*math.sin(a))
            q=[p(.075,t-.22),p(.27,t-.095),p(.27,t+.095),p(.075,t+.22)]
            quad(3,*q if side>0 else q[::-1])
    box(2,side*.82-.055,.36,-.7,side*.82+.055,.47,.77)
# Splitter and inset grille.
box(2,-.78,.31,2.14,.78,.4,2.36)
box(2,-.35,.43,2.21,.35,.54,2.276)
for x in (-.63,.36):
    box(6,x,.54,2.16,x+.27,.625,2.245)
for x in (-.76,.43):
    box(7,x,.71,-2.29,x+.33,.83,-2.245)
# Number roundels suggested by small white mirror housings.
for side in (-1,1):
    box(2,side*.6-.055,.99,.51,side*.6+.055,1.07,.65)
    box(0,side*.72-.12,1.035,.42,side*.72+.12,1.125,.66)

binary=bytearray()
views=[];accessors=[];primitives=[]
def accessor(values,typ):
    while len(binary)%4:binary.append(0)
    start=len(binary);binary.extend(struct.pack('<'+'f'*len(values),*values))
    views.append({'buffer':0,'byteOffset':start,'byteLength':len(values)*4,'target':34962})
    a={'bufferView':len(views)-1,'componentType':5126,'count':len(values)//3,'type':'VEC3'}
    if typ=='POSITION':
        a['min']=[min(values[i::3]) for i in range(3)]
        a['max']=[max(values[i::3]) for i in range(3)]
    accessors.append(a);return len(accessors)-1
for mat,(p,n) in meshes.items():
    if p: primitives.append({'attributes':{'POSITION':accessor(p,'POSITION'),'NORMAL':accessor(n,'NORMAL')},'material':mat,'mode':4})
gltf={'asset':{'version':'2.0','generator':'ToyBox original procedural car'},
      'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Turbo Racing Car'}],
      'meshes':[{'primitives':primitives}],
      'materials':[{'name':name,'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':color,'metallicFactor':m,'roughnessFactor':r}} for name,color,m,r in materials],
      'buffers':[{'byteLength':len(binary)}],'bufferViews':views,'accessors':accessors}
js=json.dumps(gltf,separators=(',',':')).encode()
js+=b' '*((-len(js))%4)
binary+=b'\x00'*((-len(binary))%4)
data=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(binary))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(binary),b'BIN\x00')+binary
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_bytes(data)
print(f'Created {OUT.name}: {len(data):,} bytes, {sum(len(p)//9 for p,n in meshes.values()):,} triangles')
