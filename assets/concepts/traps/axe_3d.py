"""도끼 함정 날의 입체 그림 (2026-11-30 사용자: 날이 입체감이 없음, 우리 게임은 2.5D).

세운 양날 도끼 머리(라브리스: 위·아래가 초승달 날, 옆은 깊게 오목, 양 끝 뿔)를 두께가 있는 쐐기(가운데 T 픽셀 → 날끝 0)로 만들어
세로축으로 PSI 만큼 돌린 모습을 픽셀마다 계산해 그린다 (정사영, 깊이 버퍼, 왼쪽 위 빛, 색은 PixelLab 날·자루 색 단계).
가운데는 자루가 세로로 꿰뚫는 쇠통(눈), 위로 자루 끝이 이어짐.
2026-11-30 사용자: 회전 각도·모양이 이상함 → 매달린 채 똑바로 서 보이게 카메라 기울기·흔들림 기울기는 0 (비틀려 보여서), 각도는 B 40°.
(PHI·ALPHA 인자는 남겨 둠.)
"""
import math
from PIL import Image
OUTL=(36,28,44); RAMP=[(44,41,63),(53,48,82),(61,61,88),(75,76,103),(99,91,123),(121,115,141),(142,137,165),(183,177,213),(218,216,222),(240,238,246)]
RODR=[(13,6,9),(40,20,38),(66,36,65),(100,50,74),(130,96,87),(195,149,124)]
W,HH,NECK=17,16,3.2
T,D=6.0,6.5
def edge(x): return HH-9.0*(x/W)**2
def width(ay): return NECK+(W-NECK)*min(1.0,ay/(HH-9.0))**2.8
def thick(x,y):
    if abs(x)>width(abs(y))+0.3: return None
    d=edge(x)-abs(y)
    if d<0: return None
    return T*min(1.0,d/D)**0.85, d
def norm(v):
    l=math.sqrt(sum(a*a for a in v)) or 1; return tuple(a/l for a in v)
L=norm((-0.55,0.45,0.75))
def rot(v,psi,phi,alpha):
    x,y,z=v
    c,s=math.cos(psi),math.sin(psi); x,z=x*c+z*s,-x*s+z*c          # 세로축(y) 돌림
    c,s=math.cos(phi),math.sin(phi); y,z=y*c-z*s,y*s+z*c            # 흔들림 (x축, + = 아래가 보는 쪽으로)
    c,s=math.cos(alpha),math.sin(alpha); y,z=y*c-z*s,y*s+z*c        # 카메라가 내려다봄
    return x,y,z
def render(psi_deg=65,phi_deg=0,alpha_deg=30,size=(44,48),hub=(22,24)):
    psi,phi,al=math.radians(psi_deg),math.radians(-phi_deg),math.radians(-alpha_deg)
    zb={}; info={}
    def put(p,n,mat,lvl=0):
        x,y,z=rot(p,psi,phi,al); n=rot(n,psi,phi,al)
        if n[2]<0: return
        k=(math.floor(hub[0]+x),math.floor(hub[1]-y))
        if zb.get(k,-1e9)<z: zb[k]=z; info[k]=(n,mat,lvl)
    st=0.12
    ny=int(2*(HH+1)/st); nx=int(2*(W+1)/st)
    for j in range(ny):
        y=-HH-1+j*st
        for i in range(nx):
            x=-W-1+i*st
            r=thick(x,y)
            if r is None: continue
            t,d=r
            e=0.05
            def tt(a,b):
                q=thick(a,b); return q[0] if q else 0.0
            tx=(tt(x+e,y)-tt(x-e,y))/(2*e); ty=(tt(x,y+e)-tt(x,y-e))/(2*e)
            lvl=1 if d<1.3 else 0
            put((x,y,t/2),norm((-tx/2,-ty/2,1)),'b',lvl)
            put((x,y,-t/2),norm((tx/2,ty/2,-1)),'b',lvl)
            if abs(x)>width(abs(y))-0.25:   # 옆(목) 면
                n=8
                for q in range(n+1):
                    put((x,y,-t/2+t*q/n),(math.copysign(1,x),0,0),'b')
    # 눈(자루가 세로로 꿰뚫는 쇠통) + 위로 자루
    R,EH=4.6,5.0
    for q in range(160):
        a=2*math.pi*q/160
        y=-EH
        while y<=EH:
            put((R*math.cos(a),y,R*math.sin(a)),(math.cos(a),0,math.sin(a)),'r', 1 if abs(abs(y)-EH)<0.8 else 0)
            y+=0.1
        for rr in range(0,36):
            r=rr*0.1
            put((r*math.cos(a),EH,r*math.sin(a)),(0,1,0),'r',1)
            put((r*math.cos(a),-EH,r*math.sin(a)),(0,-1,0),'r')
    y=EH
    while y<HH+6:
        for q in range(80):
            a=2*math.pi*q/80
            put((1.8*math.cos(a),y,1.8*math.sin(a)),(math.cos(a),0,math.sin(a)),'r')
        y+=0.1
    img=Image.new('RGBA',size,(0,0,0,0)); p=img.load()
    for (x,y),(n,mat,lvl) in info.items():
        if not(0<=x<size[0] and 0<=y<size[1]): continue
        dif=max(0.0,sum(a*b for a,b in zip(n,L)))
        h=norm((L[0],L[1],L[2]+1)); sp=max(0.0,sum(a*b for a,b in zip(n,h)))**30
        if mat=='b':
            i=0.24+0.55*dif+0.22*sp+0.22*lvl
            c=RAMP[max(0,min(len(RAMP)-1,int(i*len(RAMP))))]
        else:
            i=0.15+0.75*dif+0.3*sp+0.15*lvl
            c=RODR[max(0,min(len(RODR)-1,int(i*len(RODR))))]
        p[x,y]=c+(255,)
    # 재질 경계(날↔허브)와 바깥 테두리
    a=img.copy(); ap=a.load()
    for yy in range(size[1]):
        for xx in range(size[0]):
            if p[xx,yy][3]==0:
                if any(0<=xx+dx<size[0] and 0<=yy+dy<size[1] and p[xx+dx,yy+dy][3] for dx,dy in((1,0),(-1,0),(0,1),(0,-1))):
                    ap[xx,yy]=OUTL+(255,)
    return a
