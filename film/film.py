import sys,os,time,math,random,subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import moderngl as gl,numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
from math import sin,cos,pi,sqrt,atan2
from functools import lru_cache
V=lambda *q:np.array(q,float)
vec=lambda q:np.array(q,float)
def unit(v):return v/max(1e-9,np.linalg.norm(v))
def T(x=0,y=0,z=0):
 a=np.eye(4);a[:3,3]=x,y,z;return a
def Sc(x,y=None,z=None):
 if y==None:y=z=x
 return np.diag([x,y,z,1.])
def rot(i,j,b):
 a=np.eye(4);a[i,i]=a[j,j]=cos(b);a[i,j]=-sin(b);a[j,i]=sin(b);return a
def X(a):return rot(1,2,a)
def Y(a):return rot(2,0,a)
def Z(a):return rot(0,1,a)
def look(eye,target,roll=0):
 z=unit(eye-target);x=unit(np.cross([0,1,0],z));y=np.cross(z,x);a=np.eye(4);a[:3,:3]=np.array([x,y,z]);return Z(roll)@a@T(*-eye)
def proj(fov,aspect,near=.035,far=55):
 h=1/math.tan(fov*pi/360)
 return np.array([[h/aspect,0,0,0],[0,h,0,0],[0,0,-(far+near)/(far-near),-2*near*far/(far-near)],[0,0,-1,0]])
def align(p,q):
 y=unit(vec(q)-p);z=unit(np.cross([1,0,0] if abs(y[0])<.96 else [0,0,1],y));x=np.cross(y,z)
 a=T(*p);a[:3,:3]=np.array([x,y,z]).T;return a
def col(s):
 if type(s)!=str:return s
 return [(int(s[i:i+2],16)/255.)**2.1 for i in (0,2,4)]
class Scene:
 def __init__(self):self.v=[];self.i=[];self.n=0;self.j=0;self.joints={'room':0};self.m=np.eye(4)
 def joint(self,name,m=None):
  if name not in self.joints:self.joints[name]=len(self.joints)
  self.j=self.joints[name];self.m=m if m is not None else np.eye(4)
 def put(self,v,n,idx,c,k,m=None):
  a=self.m if m is None else self.m@m
  a3=a[:3,:3];v=v@a3.T+a[:3,3];n=n@np.linalg.inv(a3);n/=np.maximum(.0000001,np.linalg.norm(n,axis=1,keepdims=True))
  d=np.empty((len(v),11),np.float32);d[:,:3]=v;d[:,3:6]=n;d[:,6:9]=col(c);d[:,9]=k;d[:,10]=self.j
  self.v.append(d);self.i.append(idx.ravel()+self.n);self.n+=len(v)
 def grid(self,p,c,k=0,m=None,rev=1,wrap=True):
  p=np.asarray(p,float);dr=np.gradient(p,axis=0);dt=np.gradient(p,axis=1)
  if wrap:dt[:,0]=dt[:,-1]=p[:,1]-p[:,-2]
  n=rev*np.cross(dr,dt);self.put(p.reshape(-1,3),n.reshape(-1,3),indices(*p.shape[:2]),c,k,m)
 def lathe(self,profile,c,k=0,m=None,N=36):
  q=np.linspace(0,2*pi,N+1);self.grid([np.stack((np.cos(q)*max(r,.0001),np.full_like(q,h),np.sin(q)*max(r,.0001)),1) for h,r in profile],c,k,m)
 def ell(self,p,r,c,k=0,m=None,N=24):
  if type(r) in (float,int):r=[r]*3
  v,n,idx=sph(N);self.put(v,n,idx,c,k,(m if m is not None else np.eye(4))@T(*p)@Sc(*r))
 def box(self,p,d,c,k=0,m=None):
  self.put(*cube(),c,k,(m if m is not None else np.eye(4))@T(*p)@Sc(*d))
 def rod(self,p,q,r,c,k=0,r2=None,N=14):
  if r2==None:r2=r
  v,n,idx=cyl(N,r2/r);self.put(v,n,idx,c,k,align(p,q)@Sc(r,np.linalg.norm(vec(p)-q),r))
 def tube(self,pts,r,c,k=0,N=8,loop=False):
  p=np.array(pts);tangent=np.gradient(p,axis=0);tangent/=np.maximum(np.linalg.norm(tangent,axis=1,keepdims=True),.0000001)
  if loop:tangent[0]=tangent[-1]=unit(p[1]-p[-2])
  x=vec([0,0,1] if abs(tangent[0,2])<.95 else [1,0,0]);xs=[]
  for y in tangent:
   x=unit(x-y*(x@y));xs.append(x)
  q=np.linspace(0,2*pi,N+1);xs=vec(xs);zs=np.cross(xs,tangent);n=xs[:,None,:]*np.cos(q)[None,:,None]+zs[:,None,:]*np.sin(q)[None,:,None]
  g=p[:,None,:]+n*np.array(r).reshape(-1,1,1);self.put(g.reshape(-1,3),n.reshape(-1,3),indices(*g.shape[:2]),c,k)
 def ring(self,p,r,w,c,k=0,m=None,N=36):
  a=(m if m is not None else T())@T(*p)
  self.tube([(a@V(r*cos(u),0,r*sin(u),1))[:3] for u in np.linspace(0,2*pi,N+1)],w,c,k,9,True)
@lru_cache(None)
def indices(h,w):
 a=np.arange((h-1)*w,dtype=np.int32).reshape(h-1,w)[:,:-1].reshape(-1,1)
 return a+np.array([0,w,1,1,w,w+1],np.int32)
@lru_cache(None)
def sph(N):
 t,u=np.meshgrid(np.linspace(0,2*pi,N+1),np.linspace(-pi/2,pi/2,N//2+1));v=np.stack([np.cos(t)*np.cos(u),np.sin(u),np.sin(t)*np.cos(u)],-1).reshape(-1,3)
 return v,v,indices(*t.shape)
@lru_cache(None)
def cyl(N,s):
 t=np.linspace(0,2*pi,N+1);v=np.vstack([np.stack([np.cos(t)*r,np.full_like(t,y),np.sin(t)*r],1) for y,r in [(0,.0001),(0,1),(1,s),(1,.0001)]])
 n=np.stack([np.cos(t),np.full_like(t,1-s),np.sin(t)],1);flat=n*0;flat[:,1]=1
 return v,np.vstack([-flat,n,n,flat]),indices(4,N+1)
@lru_cache(None)
def cube():
 v=[];n=[];idx=[]
 for a in range(3):
  for s in [-1,1]:
   base=np.eye(3)[a]*s;u=np.eye(3)[(a+1)%3];w=np.eye(3)[(a+2)%3]
   idx+=list(np.array([0,1,2,2,1,3])+len(v))
   for i,j in [(-1,-1),(1,-1),(-1,1),(1,1)]:v.append((base+i*u+j*w)*.5);n.append(base)
 return vec(v),vec(n),np.array(idx,np.int32)
def bez(a,b,c,d,n=16):
 t=np.linspace(0,1,n)[:,None];return vec(a)*(1-t)**3+3*vec(b)*t*(1-t)**2+3*vec(c)*t*t*(1-t)+vec(d)*t**3
S=Scene()
E=S.ell;B=S.box;R=S.rod;L=S.lathe;U=S.tube;O=S.ring;J=S.joint
gold='cd9241';shine='ffdb86';iron='3c3e42';black='180f14';cream='ffdfba';pale='ffe3c7';rose='bc4764';pink='ef8b9b';wine='74283e';hair='40212a'
# 1 porcelain, 2 gilt, 3 painted steel, 4 silk, 5 hair, 6 eye, 7 lamp, 8 wet floor
def heart(x,y,z,r,c,k=2):
 a=np.linspace(0,2*pi,55)
 U([(x+r*sin(t)**3,y+r*(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))/16,z+.004*cos(t)) for t in a],r*.07,c,k,8,True)

def face():
 J('head')
 # soft china cheeks; raised glaze, hand painted blush in fragment shader
 E((0,0,0),(.175,.185,.161),pale,10,N=72)
 for s in [-1,1]:
  E((s*.174,-.022,-.008),(.034,.043,.022),cream,1)
  E((s*.176,-.02,.009),(.018,.025,.007),'d68974')
  E((s*.184,-.063,.002),.010,shine,2)
  m=Y(s*.356)@X(.12)@Sc(.855,.855,1.)
  E((0,0,.155),(.048,.052,.014),'643b31',1,m,36)
  E((0,-.003,.158),(.046,.048,.014),'ffecd3',1,m,36)
  E((-s*.003,-.001,.17),(.034,.039,.009),'301c1b',6,m,36)
  E((-s*.003,-.003,.173),(.029,.034,.009),'945437',6,m,36)
  E((-s*.003,.001,.178),(.022,.028,.008),'160f1b',6,m,36)
  E((-.013,.015,.186),.0073,'fff8de',7,m,16);E((.008,.008,.186),.0027,'ffe5bd',7,m,12)
  def mp(a):return (m@V(*a,1))[:3]
  U([mp((s*.048*cos(t),.048*sin(t),.163)) for t in np.linspace(-.1,pi,23)],np.linspace(.005,.001,23),black,0)
  for i in range(3):
   a=.2+i*.23;u=s*.046*cos(a);v=.046*sin(a)
   U(bez(mp((u,v,.159)),mp((u+.012*s,v+.004,.16)),mp((u+.012*s,v+.006,.161)),mp((u+.015*s,v+.012,.164)),7),np.linspace(.0035,.0004,7),black)
  U(bez((s*.026,.056,.151),(s*.054,.087,.148),(s*.09,.052,.131),(s*.104,.042,.116)),np.linspace(.005,.0008,16),hair)
 E((0,-.048,.153),(.014,.011,.011),'ffd7b4',1)
 E((0,-.092,.141),(.022,.0075,.004),'be5352',1)
 U([(x,-.091+.011*(x/.045)**2,.142-.002*(x/.045)**2) for x in np.linspace(-.045,.045,27)],.0025,'66242b')
 for s in [-1,1]:E((s*.044,-.08,.139),.0036,'7a3333')
 E((0,.028,-.045),(.194,.195,.162),hair,5,N=48)
 for s in [-1,1]:
  for i in range(15):
   h=i/14
   pts=bez((-.018*s,.134+.06*h,.116-.15*h),(.042*s,.121+.12*h,.16-.17*h),(.178*s,.091+.097*h,.106-.19*h),(.18*s,-.023+.051*h,.007-.13*h),22)
   U(pts,.009+.019*np.sin(np.linspace(0,pi,22)),['412029','532d2a','482225'][i%3],5,10)
   U(pts+V(0,.003,.025),.0015,'815042',5)
  # Grosgrain bows
  base=T(.157*s,.137,.096)@Z(-s*.46)@Sc(1.11)
  for a in [-1,1]:
   m=base@Z(a*.23)
   E((a*.043,0,0),(.045,.042,.023),rose,4,m)
   E((a*.066,0,.011),(.018,.031,.012),wine,4,m)
   E((a*.031,.005,.014),(.021,.007,.008),pink,4,m)
   B((a*.022,-.051,0),(.031,.089,.012),rose,4,m@Z(a*.16))
  E((0,0,.015),(.018,.025,.019),pink,4,base)
  E((0,0,.033),.009,shine,2,base)
  J('curl'+str(s))
  for j in range(6):
   r=j*pi/3
   p=[];radius=[]
   for i in range(51):
    u=i/50;w=.028*(1-u*.78);a=9.*u+r
    x=.119*sin(5.2*u)+.155*u+.055*sin(11.3*u);y=.092*sin(5.45*u)-.231*u-.02*(1-cos(u*11))+.066*max(0,u-.72)*3.51
    p.append([s*(x+w*cos(a)),y+.8*w*sin(a),-.085*u+.054*sin(7*u)+w*cos(a+.4)])
    radius.append((.035+.009*sin(u*pi))*((1-u)**.64)+.0007)
   U(p,radius,['492327','5b322e','351b22'][j%3],5,10)
   U(vec(p)+V(0,.003,.019)*(1-np.linspace(0,.98,51)[:,None]),np.array(radius)*.068,'895040',5)
  J('head')
def body():
 J('torso')
 L([(-.075,.061),(.015,.102),(.066,.087),(.119,.092),(.21,.129),(.25,.139),(.279,.129),(.3,.086),(.312,.036)],cream,1,Sc(1,1,.76))
 L([(.008,.102),(.07,.091),(.13,.1),(.211,.135),(.231,.139),(.234,.134)],rose,4,Sc(1,1,.78))
 for s in [-1,1]:
  U(bez((s*.09,.208,.076),(s*.1,.26,.089),(s*.124,.296,.043),(s*.11,.285,-.059)),.014,pink,4)
  U(bez((0,.214,.11),(s*.043,.252,.105),(s*.102,.239,.079),(s*.137,.204,.012)),.006,shine,2)
  U(bez((0,.001,.085),(s*.036,.034,.076),(s*.104,.063,.04),(s*.099,.071,-.01)),.01,gold,2)
  U(bez((s*.042,.035,.076),(s*.067,.1,.061),(s*.061,.15,.09),(s*.102,.227,.074)),.0028,pink,4)
 for j in range(3):E((0,.038+.015*j,.084),.005,shine,2)
 R((0,.28,0),(0,.392,0),.051,cream,1,.046)
 O((0,.32,0),.049,.007,gold,2)
 heart(0,.151,.106,.043,shine)
 E((0,.149,.109),(.013,.019,.008),'bb122e',6)
 for s in [-1,1]:E((s*.146,.253,0),.04,gold,2)
 J('skirt')
 def sk(u,a,d=0):
  r=.094+.255*u**.72-.041*u*u+(.01+.013*u)*cos(18*a)*u**.65+d
  return [r*cos(a),.05-.435*u+.009*u*cos(18*a),r*.89*sin(a)]
 aa=np.linspace(0,2*pi,181)
 for lo,hi,c,k in [(0,1,rose,4),(.841,.96,pink,4),(.85,.865,shine,2),(.957,.984,gold,2)]:
  S.grid([[sk(u,a,0 if hi==1 else .001+(.0008 if k==2 else 0)) for a in aa] for u in np.linspace(lo,hi,23 if lo==0 else 4)],c,k,rev=-1)
 for j in range(18):
  a=j*pi/9
  U([sk(u,a,.001) for u in np.linspace(.03,1,21)],.0019,'fa9e9c',4)
  for b in [-1,1]:
   U([sk(.73-.095*u,a+b*(.065*sin(pi*u)+.012*u),.003) for u in np.linspace(0,1,14)],.0029,'f3b88f',2)
  for u in [.56,.77,.9]:E(sk(u,a,.005),.005,shine,2,N=10)
 U([sk(1-.021*abs(sin(a*36)),a,.002) for a in np.linspace(0,2*pi,433)],.005,'ffe5c6',4)
 J('key')
 R((.018,0,0),(-.221,0,0),.021,gold,2)
 for x in [-.018,-.046,-.172,-.188]:R((x,0,0),(x-.011,0,0),.033,shine,2)
 for s in [-1,1]:
  O((0,0,0),.061,.018,gold,2,T(-.241,s*.066,0)@X(pi/2))
  O((0,0,0),.059,.004,shine,2,T(-.241,s*.066,.017)@X(pi/2))
 E((-.222,0,0),(.045,.033,.022),gold,2)
 for s in [-1,1]:
  j=str(s)
  for name,length,r in [('arm',.266,.033),('fore',.242,.029),('thigh',.389,.051),('calf',.365,.043)]:
   J(name+j)
   L([(0,r*.64),(.023,r*1.04),(.052,r*1.07),(.095,r*1.06),(length*.79,r*.79),(length-.022,r*.73),(length-.009,r*.66)],cream,1)
   O((0,.027,0),r*1.03,.004,gold,2)
   O((0,length-.021,0),r*.73,.0035,gold,2)
   E((0,length,0),r*.81,gold,2)
   R((-r*.85,length,0),(r*.85,length,0),r*.38,iron,2,N=18)
   R((-r*.9,length,0),(r*.9,length,0),r*.24,shine,2)
   if name=='calf':
    for h in [-1,1]:
     a=np.linspace(.15,1,46)
     U([(.037*cos(u*9*h),.148+.211*u,.037*sin(u*9*h)) for u in a],.008,rose,4)
  J('foot'+j)
  L([(-.161,.023),(-.154,.03),(-.107,.039),(-.063,.037),(-.031,.031),(.006,.035)],pink,4,Sc(1,1,1.15))
  O((0,-.039,0),.036,.005,gold,2)
  J('hand'+j)
  E((0,.039,0),(.033,.046,.016),cream,1)
  for i in range(4):
   x=(i-1.5)*.014;y=.128-.011*abs(i-1.3)
   U(bez((x,.057,0),(x,.079,0),(x*1.37,y-.015,.009),(x*1.42,y,.016)),np.linspace(.0075,.004,16),pale,1)
  U(bez((-s*.02,.022,0),(-s*.037,.035,.005),(-s*.045,.05,.015),(-s*.046,.066,.026)),np.linspace(.011,.005,16),pale,1)

def corridor():
 J('room')
 random.seed(40)
 B((0,-.053,.5),(4.7,.10,27),'43545a',8)
 B((0,3.79,.5),(4.7,.13,27),'3b4449',3)
 for s in [-1,1]:
  B((s*2.27,1.85,.5),(.16,3.7,27),'465052',3)
  for k in range(-6,7):
   z=k*2.
   B((s*2.17,1.52,z),(.08,2.95,1.96),random.choice(['51595c','55666b','455253']),3)
   B((s*2.097,1.77,z-.97),(.23,3.6,.119),'393333',3)
   B((s*1.967,1.77,z-.97),(.052,3.6,.24),'574337',3)
   for i in range(8):
    y=.28+i*.43
    R((s*1.961,y,z-.998),(s*1.914,y,z-.998),.028,'817762',2,N=6)
   B((s*2.008,.29,z),(.11,.55,1.84),'393e41',3)
   for i in range(5):B((s*1.94,.066+i*.096,z),(.09,.028,1.76),'657075',3)
   for y in [2.62,2.74,2.86]:B((s*2.07,y,z),(.13,.05,1.98),'78543d',3)
   if (k+s)%3==0:
    B((s*2.035,1.57,z+.12),(.21,1.08,1.25),'24272a',3)
    for i in range(10):B((s*1.915,1.1+i*.11,z+.12),(.06,.055,1.17),'51636a',3)
   else:
    R((s*2.06,.52,z-.65),(s*2.06,2.8,z-.65),.037,'7c776b',2)
    if k%4==1:
     B((s*2,1.62,z-.65),(.26,.52,.32),'68625c',3)
     B((s*1.834,1.71,z-.65),(.075,.091,.12),'4f2719',3)
   if s==1:
    B((0,3.485,z-.97),(4.28,.18,.24),'352e2b',3)
    if k%4==1:
     B((0,3.344,z-.97),(1.43,.13,.43),'566268',3)
     for o in [-.093,.093]:B((0,3.25,z-.97),(1.21,.044,.049),'a0e9ff' if k in [-3,-1,3] else '555459',7 if k in [-3,-1,3] else 3)
   for i in range(3):
    x=s*(1.78-i*.37);r=[.195,.12,.086][i]
    R((x,3.12,z-1),(x,3.12,z+1),r,['885441','455159','484a50'][i],3,N=22)
    for w in [-.92,.3]:
     R((x,3.12,z+w),(x,3.12,z+w+.1),r+.028,'6d665c',2,N=20)
  for y in [.63,.85]:R((s*1.93,y,-12),(s*1.93,y,13),.034,'886647',2)
  for x in [.98,1.75]:
   B((x*s,.004,.5),(.037,.012,27),'bfa36b',3)
  for k in range(-12,14):
   B((s*1.87,.008,k),(.16,.014,.44),'dca446',3,Y(-s*.48))
 B((0,1.8,-9),(4.4,3.6,.3),'2b3334',3)
 for s in [-1,1]:
  B((s*.63,1.39,-8.79),(1.23,2.74,.15),'484240',3)
  B((s*.61,1.96,-8.68),(.6,.38,.1),'152528',2)
  for i in range(-2,3):B((s*.61+i*.105,1.96,-8.61),(.026,.4,.025),'5a473b',3)
  B((s*1.57,2.48,-8.64),(.24,.29,.24),'4f3324',3)
  B((s*1.58,2.26,-8.68),(.38,.12,.29),'585041',3)
  for z in ([-3,6.99] if s==1 else [2.97]):
   B((s*1.892,2.3,z),(.19,.42,.39),'29252a',3)
   B((s*1.876,2.31,z+.23),(.107,.149,.11),'ff3515',7)
   B((s*1.88,2.28,z+.296),(.21,.019,.012),'443435',2)
 # sagging wires
 for i in range(9):
  x=random.choice([-1,1])*random.uniform(.5,1.6);z=random.choice([-6,-2,2,6])
  U(bez((x,3.52,z-1),(x+.3,2.42,z),(x-.4,random.uniform(2.05,3.1),z+2),(x,3.63,z+3),24),.014,'211d1b',3)
def props():
 J('torch')
 for z,r,h,c in [(0,.048,.31,'1b2429'),(-.032,.062,.062,'615844'),(-.085,.073,.074,'1b252c'),(-.105,.077,.016,'d89944')]:
  R((0,0,z),(0,0,z+h),r,c,2,N=40)
 for i in range(9):
  O((0,0,0),.059 if i<5 else .047,.005,'4e4d46',2,T(0,0,-.042+i*.014)@X(pi/2))
 for i in range(4):E((-.035,-.017,.125+i*.029),(.039,.045,.017),'493827',3)
 J('glove')
 L([(-.52,.15),(-.29,.089),(-.18,.098),(-.14,.085),(-.103,.064),(-.07,.067),(-.02,.053)],'b1682e',3)
 for y in [-.155,-.111,-.074,-.047,-.02]:O((0,y,0),.061+max(0,-y-.085)*.35,.011,'252729',2)
 E((0,.049,0),(.058,.082,.034),'282831',3)
 for i in range(4):
  x=(i-1.5)*.025;y=.202-.013*abs(i-1.6)
  U(bez((x,.088,0),(x,.13,-.008),(x*1.6,y-.025,-.017),(x*1.7,y,-.034)),np.linspace(.015,.011,16),'37363a',3)
  E((x*1.7,y,-.034),.011,'29282d',3)
  E((x,.094,.017),(.014,.023,.012),'615043',3)
 U(bez((.03,.025,0),(.068,.027,-.007),(.078,.06,-.02),(.086,.084,-.034)),np.linspace(.023,.012,16),'3b3531',3)
 E((.086,.084,-.034),.012,'40382f',3)
def build():
 corridor();face();body();props()
 print('mesh',S.n,len(S.joints),flush=True)
def smooth(a,b,t):
 v=min(1,max(0,(t-a)/(b-a)));return v*v*(3-2*v)
def curve(t,*keys):
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if t<b:
   f=smooth(a,b,t);return vec(x)*(1-f)+vec(y)*f
 return vec(keys[-1][1])
def window(t,a,b,c,d):return smooth(a,b,t)*(1-smooth(c,d,t))
def pos(m):return m[:3,3]
def two(p,q,h,a,b):
 d=q-p;length=max(.0001,np.linalg.norm(d));v=d/length;length=min(length,a+b-.00001)
 u=(a*a-b*b+length**2)/(2*length);r=sqrt(max(0,a*a-u*u))
 center=p+u*v+r*unit(h-v*(h@v));return center,p+length*v

def animate(t):
 # First-person blocking in metres
 k=lambda *q:curve(t,*q)
 w=lambda a,b,c,d:window(t,a,b,c,d)
 m={};m['room']=T()
 awake=smooth(4.05,5.32,t);angry=smooth(30.4,34.8,t)*(1-smooth(40,40.9,t))
 attack=smooth(36.55,39.76,t)*(1-smooth(40.,40.4,t))
 fallen=smooth(40.,40.8,t);kneel=smooth(41.,43.,t)
 hurry=w(33,35.3,39.7,40.1);walk=w(0,.35,5.7,6.9)+w(10,11.7,13.2,14.)+w(19,20,20.8,22)
 bob=.025*walk*sin(10*t)+.055*hurry*sin(19*t)
 sidestep=w(14,14.85,16.,16.8)
 bow=w(11,11.64,12.04,12.98)+w(17.15,17.86,18.4,19.02)+w(23.56,24.34,24.8,25.7)
 cx=k((0,-.56),(4,.31),(7,.12),(11,-.15),(14,-.08),(20,.05),(23,-.25),(27,.1),(31,.22),(35,-.41),(39.8,.1),(40.85,-.43),(54,-.43))+.53*sidestep+.028*sin(t*1.8)+.047*sin(t*6.9)*hurry
 cz=k((0,7.3),(5.3,2.44),(7.6,1.03),(10.42,1.09),(13.4,2.75),(18.8,2.65),(21,3.14),(23,2.78),(28,2.74),(30,3.18),(32.4,3.87),(33.8,4.31),(36.6,6.99),(39.78,9.4),(40.85,9.95),(54,9.95))
 camduck=w(16.66,17.33,18,18.55)+w(24.69,25.42,25.82,26.32)
 cy=1.403+.01*sin(3*t)+bob-.49*camduck+.105*w(18.8,19.22,19.26,19.75)-1.18*fallen+.14*w(39.83,40.05,40.11,40.39)
 eye=V(cx,cy,cz)
 step=w(14.43,15.46,16.46,17.32)
 rootz=k((0,0),(10,0),(11,.08),(17,.09),(20,.14),(23,.28),(28,.29),(29.3,.55),(31,.59),(32,.86),(33,1.0),(36.2,1.16),(37,1.73),(38,4.31),(39,7.12),(39.72,8.928),(40.35,9.07),(42.8,8.82),(54,8.82))
 rootx=.52*step+.087*sin(2.1*t)*attack-.067*bow+.07*sin(t*10.1)*hurry
 lookx=k((0,1.82),(2.,-.85),(3.68,.1),(6.75,-.01),(11,.0),(14,.0),(20,.0),(27,.0),(32.6,0),(34.35,.91),(35.5,.12),(38.9,0),(39.78,0),(40.95,-.15),(44,-.15),(48.2,.02),(54,.02))+.38*sidestep
 looky=k((0,1.32),(1.58,.04),(3.4,.95),(5.3,1.014),(6.83,1.38),(10.51,1.4),(12.6,.86),(16,.92),(22,.91),(28,.94),(31,.98),(36,1.14),(38.75,1.24),(39.77,1.498),(40.16,2.),(40.94,.43),(43,.42),(45,.48),(47,.654),(54,.67))-.18*camduck
 roll=.008*sin(2.31*t)+.013*walk*sin(t*5)+.03*hurry*sin(9.76*t)+k((0,0),(31,0),(35,-.09),(39.65,.03),(40.19,-.34),(40.77,.57),(40.95,.36),(41.33,.34))
 target=V(lookx+.025*sin(t*2.45),looky+.019*sin(t*2.14)+bob*.47,rootz)
 fov=k((0,60),(3.4,47),(6,48),(9.7,47),(12.8,46),(19,51),(20.5,46),(26.8,51),(29.7,47),(31,42),(34.8,44),(36,30),(37.5,36),(39.76,59),(40.8,61),(44,62),(49.6,48))
 cam=look(eye,target,roll);inv=np.linalg.inv(cam)
 projcam=proj(fov,16/9)
 lamp=pos(inv@T(.27,-.13,-.08))
 aim=target+V(0,.165,0)*w(12.1,13,39.3,39.6)+V(.13*sin(t*3),.15*cos(t*2.7),0)+V(1.5,-1.21,0)*(1-smooth(1.47,3.24,t))
 if t>40.75:lamp=V(-.88,.131,9.51);aim=V(.35,.71,8.66)
 m['torch']=inv@T(.246+.008*sin(t*2),-.171+bob*.28-fallen,-.345)@Y(.31)@X(.17)
 reach=w(11.6,12.86,13.47,14.22)+w(21.91,22.54,22.96,23.4)+w(38.77,39.54,40.03,40.33)
 m['glove']=inv@T(-.185-.15*(1-reach),-.147-.42*(1-reach),-.454)@Z(-.32)@X(-1.01+.34*reach)@Y(.3)
 if t>=40.72:m['glove']=T(-.235,.048,9.29)@Y(-.3)@X(-1.48)@Z(.07)
 # Doll
 spin=2*pi*(smooth(19.63,21.21,t)+smooth(26.45,27.68,t))
 twist=pi*smooth(31.6,32.94,t)+2*pi*smooth(34.43,35.46,t)+2*pi*smooth(35.51,36.2,t)
 twist*=1-smooth(40,40.72,t)
 jump=.18*w(19.24,19.56,19.61,19.96)
 stamp=w(29.6,29.92,30,30.17)+w(30.3,30.5,30.55,30.67)+w(30.81,30.99,31.02,31.12)
 hipheight=.911-.151*bow+jump+.026*stamp-.589*kneel-.115*w(36.63,37.65,39,39.52)-.171*w(32.1,32.6,35.7,36.7)+.027*sin(t*19.)*attack
 hip=T(rootx,hipheight,rootz)@Y(spin+.105*sin(2.4*t)*awake-.24*kneel)
 bodyangle=.33*bow+.13*(1-awake)+.28*attack+.39*kneel+.15*w(43,44,45.85,47)
 torso=hip@X(bodyangle)@Z(.036*sin(t*2.3)*awake+.095*angry*sin(t*6))@Y(twist)
 m['torso']=torso;m['skirt']=hip@Y(.077*sin(t*2.4)+twist*.26)@Z(.039*sin(t*2.6)+.087*step+.11*attack*sin(13*t))@Sc(1+.315*(w(19.12,19.75,21.25,21.88)+w(26.33,26.91,27.72,28.29)),1-.41*kneel,1+.37*(w(19.12,19.75,21.25,21.88)+w(26.33,26.91,27.72,28.29)))
 keyang=3.3*smooth(3.78,5.59,t)+1.83*smooth(6.3,7.04,t)+max(0,min(t-11,19))*1.43+max(0,min(t-30,6.47))**2*1.93
 m['key']=torso@T(-.064,.087,-.068)@X(keyang+.1*angry*sin(t*66))
 tilt=k((0,.09),(5.09,.02),(5.83,.23),(6.67,.02),(7.85,-.15),(9.49,-.21),(11,.04),(14,.08),(16,-.15),(18,0),(22,.13),(24,-.06),(28.9,.34),(29.14,.31),(29.4,-.15),(30.7,-.14),(31.26,.31),(32.23,.31),(32.41,-.77),(34.4,-.77),(34.53,.12),(37,.037),(40,-.03),(43,-.18),(45,.27),(47,-.25),(51,.04))
 headbase=pos(torso@T(0,.382,0))
 towards=unit(eye-headbase)
 yaw=atan2(towards[0],towards[2]);pitch=-math.asin(towards[1])
 head= T(*headbase)@Y(spin+yaw*.86*awake)@Z(tilt+.026*sin(t*2.99))@X(.76*(1-awake)+.8*pitch+.28*bow+.22*w(43,44,45.5,46.3))@T(0,.129,0)
 m['head']=head
 for s in [-1,1]:
  j=str(s)
  m['curl'+j]=head@T(s*.166,.119,-.026)@Z(s*(.092*sin(t*3)*awake+.07*sin(t*9)*bow+.28*sin(8*t)*angry+.44*jump))@Y(s*.18*sin(4*t))
  kneephase=t*16.55+(pi if s<0 else 0)
  stride=attack*sin(kneephase);lift=max(0,cos(kneephase))*attack
  foot=V(rootx+s*.037+.045*s*bow+s*(.055+.093*w(32.1,32.6,35.7,36.7))*angry,.16+jump+.116*stamp*(s>0)+.165*lift,rootz-s*.046+.197*stride-.28*bow*(s<0))
  foot[0]+=.125*s*(w(14.35,14.84,15.05,15.47)+w(16.49,16.83,16.97,17.39))
  foot+=V(s*.08,.01,-.5)*kneel
  leg=pos(hip@T(s*.072,0,0))
  passe=w(19.17,19.86,20.9,21.4)+w(26.39,26.91,27.61,28.24)
  if s==1:foot+=V(.046*cos(spin),.169,-.046*sin(spin))*passe
  knee,ankle=two(leg,foot,V(s*(.42+2.*passe-1.17*angry)*cos(spin),-kneel,1.-2.*angry-s*1.72*passe*sin(spin)),.389,.365)
  m['thigh'+j]=align(leg,knee);m['calf'+j]=align(knee,ankle)
  m['foot'+j]=T(*ankle)@Y(s*.15+spin)@X(.6*lift+1.38*kneel)
  # Targets relative to upper chest. Elbows articulate around shoulder-wrist planes.
  h=k((0,[.246,-.46,.058]),(4.22,[.246,-.46,.058]),(5.3,[.361,.099,.19] if s>0 else [.39,-.24,.21]),(6.18,[.044,-.024,.176]),(7.48,[.047,-.019,.161]),(8.38,[.052,.04,.177]),(9.1,[.064,.111,.21]),(9.8,[.061,.12,.204]),(10.65,[.376,-.167,.16]),(11.53,[.418,-.226,.14]),(12.13,[.406,-.174,.19]),(13.1,[.135,-.034,.486] if s<0 else [.414,-.237,.188]),(14,[.26,-.425,.119]),(15.45,[.531,.03,.089] if s>0 else [.092,.457,.062]),(16.38,[.53,.03,.089] if s>0 else [.092,.457,.062]),(17.77,[.396,-.244,.083]),(18.61,[.407,-.24,.103]),(19.48,[.133,.465,.074]),(20.9,[.113,.463,.072]),(21.59,[.316,.079,.248]),(21.84,[.032,.052,.289]),(22.07,[.143,.047,.28]),(22.25,[.032,.052,.289]),(22.64,[.323,.021,.267]),(23.56,[.374,-.106,.099]),(24.55,[.39,-.261,.069]),(25.61,[.442,-.093,.093]),(26.84,[.112,.468,.063]),(28.03,[.113,.468,.066]),(28.72,[.212,-.178,.122]),(30.02,[.162,-.181,.128]),(31.16,[.183,-.168,.129]),(31.49,[.305,-.46,.049]),(32.41,[.384,-.15,-.176]),(32.72,[.395,.09,-.257]),(33.82,[.412,.093,-.017]),(34.45,[.341,.31,.07]),(35.74,[.594,.048,.04]),(36.45,[.301,-.381,-.159]),(37.24,[.306,-.135,-.424]),(39.34,[.22,.129,-.47]),(40.5,[.19,-.32,.093]),(43,[.232,-.359,.21]),(44.56,[.12,-.281,.388]),(46,[.17,-.258,.371]),(47.73,[.09,-.12,.228]),(50.77,[.052,-.039,.179]))
  h[0]*=s
  sh=pos(torso@T(s*.146,.253,0));wr=pos(torso@T(*h)@T(0,.253,0))
  if t>41 and s<0:wr=wr*(1-w(42.9,43.75,45.9,47.1))+V(-.218,.16+.06*sin(t*7),9.11)*w(42.9,43.75,45.9,47.1)
  bend=V(s*(.77+.22*angry),-.85+angry*2.6,-.68+angry*1.4)
  elbow,wr=two(sh,wr,torso[:3,:3]@bend,.266,.242)
  m['arm'+j]=align(sh,elbow);m['fore'+j]=align(elbow,wr)
  hv=unit(wr-elbow)
  if s>0:
   wave=w(4.73,5.19,5.61,6.04);hv=hv*(1-wave)+wave*V(.49*sin(18*t),.97,0)
  gentle=w(5.6,6.27,10.07,10.51)+w(21.53,21.8,22.54,22.85)+w(47,48,51,52)
  hv=hv*(1-.9*gentle)+gentle*V(-s*.34,.93,-.038)
  arch=w(19.12,19.48,21.03,21.53)+w(26.18,26.78,28,28.57)+(w(14.5,15.46,16.3,16.98) if s<0 else 0)
  hv=hv*(1-arch)+arch*V(-s*.9,.44,.02)
  broken=w(32.18,32.51,35.9,36.3);hv=hv*(1-broken)+broken*V(-s*.27,-1,.22)
  m['hand'+j]=align(wr,wr+hv)@Y(s*1.23*w(21.56,21.87,22.42,22.89))
 power=(1.92+min(8.,cz-rootz)*1.12)*(.065+.935*smooth(1.31,2.51,t))*(1-.28*angry*sin(t*12)**6)*(1-.67*fallen)
 return m,eye,target,lamp,aim,projcam,cam,power,V(rootx,0,rootz)

def title():
 im=Image.new('RGBA',(1920,1080));d=ImageDraw.Draw(im)
 def line(s,y,path,size,gap,c):
  try: f=ImageFont.truetype(path,size)
  except OSError: f=ImageFont.load_default(size=size)
  x=(1920-sum(f.getlength(i) for i in s)-(len(s)-1)*gap)*.5
  for i in s:
   d.text((x,y),i,font=f,fill=c,anchor='ls');x+=f.getlength(i)+gap
 line('ROSALIE',601,'BOD_R.TTF',157,32,'#ffe9ce')
 line('T H E    D U E T',704,'GARA.TTF',32,6,'#e0b389')
 for s in [-1,1]:
  d.line((960+s*57,360,960+s*221,360),fill='#a77d50',width=2)
  d.ellipse((960+s*34-5,355,960+s*34+5,365),fill='#ffdeb3')
 d.line([(960+22*sin(a)**3,359-1.33*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))) for a in np.linspace(0,2*pi,90)],fill='#f0b490',width=3)
 return im
class Render:
 def __init__(self,W,H):
  self.W=W;self.H=H
  self.c=c=gl.create_standalone_context(require=330)
  print(c.info['GL_RENDERER'],flush=True)
  vb=c.buffer(np.vstack(S.v).tobytes());ib=c.buffer(np.concatenate(S.i).astype('u4').tobytes())
  vsh="""#version 330
  uniform mat4 Vp,Light,M[64];
  in vec3 p,n,b;
  in float t,j;
  out vec3 P,N,C,local;
  flat out int mat;
  out vec4 sh;
  void main(){
   mat4 m=M[int(j)];
   P=(m*vec4(p,1)).xyz;N=mat3(m)*n;local=p;C=b;mat=int(t);
   sh=Light*vec4(P,1);gl_Position=Vp*vec4(P,1);
  }"""
  self.pr=c.program(vertex_shader=vsh,fragment_shader=open('main.frag').read())
  self.ds=c.program(vertex_shader=vsh,fragment_shader='#version 330\nvoid main(){}')
  self.A=c.vertex_array(self.pr,[(vb,'3f 3f 3f 1f 1f','p','n','b','t','j')],ib)
  self.D=c.vertex_array(self.ds,[(vb,'3f 28x 1f','p','j')],ib)
  self.post=c.program(vertex_shader="""#version 330
  out vec2 uv;
  void main(){uv=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);gl_Position=vec4(uv*2.-1.,0.,1.);}""",fragment_shader=open('post.frag').read())
  self.quad=c.vertex_array(self.post,[])
  self.sh=c.depth_texture((2048,2048));self.sh.compare_func='<=';self.sf=c.framebuffer([],self.sh)
  self.noise=c.texture((512,512),1,np.random.default_rng(11).integers(0,256,size=(512,512),dtype=np.uint8).tobytes());self.noise.build_mipmaps()
  self.dep=c.depth_texture((W,H));self.dep.compare_func='';self.dep.filter=(gl.NEAREST,gl.NEAREST)
  self.rgb=c.texture((W,H),4,dtype='f2');self.rgb.repeat_x=self.rgb.repeat_y=False
  self.fb=c.framebuffer(self.rgb,self.dep)
  self.ref=c.texture((W//2,H//2),4,dtype='f2');self.ref.repeat_x=self.ref.repeat_y=False;self.rf=c.framebuffer(self.ref,c.depth_renderbuffer(self.ref.size))
  self.out=c.simple_framebuffer((W,H),components=4)
  self.art=c.texture((1920,1080),4,title().tobytes());self.art.build_mipmaps()
  self.motes=c.program(vertex_shader="""#version 330
  in vec4 seed;
  uniform mat4 vp;
  uniform vec3 lamp,aim;
  uniform float t,res;
  out float alpha;
  void main(){
   vec3 p=seed.xyz;
   p.x+=.11*sin(t*.96+p.z*3.);
   p.y=mod(p.y-.047*t+.036*sin(p.x*19.+t*1.4),3.5);
   p.z+=.11*cos(.75*t+p.x*11.);
   gl_Position=vp*vec4(p,1.);
   float z=gl_Position.w;
   gl_PointSize=clamp((.54+seed.w*1.72)*res/max(.2,z),1.,9.);
   alpha=.36*smoothstep(.865,.988,dot(normalize(p-lamp),normalize(aim-lamp)))*smoothstep(.24,.91,z)*(1.-smoothstep(3.1,6.,z))*(.56+.44*cos(p.x*8.+t));
  }""",fragment_shader="""#version 330
  in float alpha;
  out vec4 frag;
  void main(){frag=vec4(1.,.82,.57,alpha*(1.-smoothstep(.04,.49,length(gl_PointCoord-.5))));}""")
  seeds=np.random.default_rng(46).uniform([-2.,0.,-7.,0.],[2.,3.55,11.,1.],(2950,4)).astype('f4')
  self.moteva=c.vertex_array(self.motes,[(c.buffer(seeds.tobytes()),'4f','seed')])
  self.pr['shadow']=0;self.pr['noiseTex']=1;self.pr['ref']=2
  self.post['scene']=3;self.post['depth']=4;self.post['art']=5
 def frame(self,t):
  m,eye,target,lamp,aim,pr,cam,power,root=animate(t)
  c=self.c;c.enable(gl.DEPTH_TEST)
  M=np.tile(np.eye(4),(64,1,1))
  for k,j in S.joints.items():M[j]=m[k]
  send=lambda a:a.T.astype('f4').tobytes()
  LVP=proj(88,1,.06,40)@look(lamp,aim)
  for p in [self.ds,self.pr]:p['M'].write(M.transpose(0,2,1).astype('f4').tobytes())
  M[S.joints['torch']]=T(0,0,-80);M[S.joints['glove']]=T(0,0,-80)
  self.ds['M'].write(M.transpose(0,2,1).astype('f4').tobytes())
  self.sf.use();self.sf.clear();self.ds['Vp'].write(send(LVP));self.D.render()
  self.sh.use(0);self.noise.use(1)
  p=self.pr;p['Light'].write(send(LVP));p['light'].value=tuple(lamp);p['dir'].value=tuple(unit(aim-lamp));p['root'].value=tuple(root);p['time']=t;p['power']=float(power);p['ratio']=.5;p['red']=.52+.28*sin(t*2.9)+.76*smooth(31,33,t)
  self.rf.use();self.rf.clear();p['mirror']=1;p['eye'].value=tuple(eye*V(1,-1,1));p['Vp'].write(send(Sc(1,-1,1)@pr@cam@Sc(1,-1,1)));self.A.render()
  self.ref.use(2)
  self.fb.use();self.fb.clear(.01,.02,.022);p['mirror']=0;p['eye'].value=tuple(eye);p['Vp'].write(send(pr@cam));self.A.render()
  c.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
  c.blend_func=gl.SRC_ALPHA,gl.ONE
  ds=self.motes;ds['t']=t;ds['res']=self.W/960;ds['vp'].write(send(pr@cam));ds['lamp'].value=tuple(lamp);ds['aim'].value=tuple(aim)
  self.moteva.render(mode=gl.POINTS)
  c.disable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
  self.rgb.build_mipmaps(0,5);self.rgb.filter=(gl.LINEAR,gl.LINEAR)
  self.rgb.use(3);self.dep.use(4);self.art.use(5);self.out.use();c.disable(gl.DEPTH_TEST)
  p=self.post;q=pr@cam@V(*aim,1)
  p['ray'].write(send(np.linalg.inv(cam)@Sc(1/pr[0,0],1/pr[1,1],1)));p['origin'].value=tuple(eye);p['dust']=1
  p['aim'].value=tuple(q[:2]/q[3]*.5+.5);p['time']=t
  p['fade']=smooth(0,1,t)*(1-.996*window(t,39.8,39.95,40.77,41.38))*(1-smooth(48.85,50.67,t))
  p['card']=window(t,50.36,51.34,53.44,54)
  self.quad.render(vertices=3)
  return self.out.read(components=3,alignment=1)

if __name__=='__main__':
 build()
 if sys.argv[1]=='still':
  W=int(sys.argv[2]);H=int(W*9/16);r=Render(W,H)
  for a in sys.argv[3:]:
   st=time.time()
   im=Image.frombytes('RGB',(W,H),r.frame(float(a))).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
   im.save('preview'+a+'.jpg',quality=94)
   print(a,round(time.time()-st,3),flush=True)
