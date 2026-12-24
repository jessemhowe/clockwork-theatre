import os,sys,subprocess,wave
os.chdir(os.path.dirname(os.path.abspath(__file__)))

import numpy as np,imageio_ffmpeg
ff=imageio_ffmpeg.get_ffmpeg_exe()
sr=48000
def read(f):
 return np.frombuffer(subprocess.check_output([ff,'-v','error','-i',f,'-ar','48000','-ac','2','-f','f32le','-']),np.float32).reshape(-1,2).astype(float)
a={
  "run": "audio/run.wav",
  "servo": "audio/servo.wav",
  "hall": "audio/hall.wav",
  "voice": "audio/voice.wav",
  "hit": "audio/hit.wav",
  "gear": "audio/gear.wav",
  "box": "audio/box.wav",
  "step": "audio/step.wav",
  "invite": "../game/audio/invitation.wav"
}
sounds={k:read(f) for k,f in a.items()}
def db(x):return round(20*np.log10(max(1e-8,x)),1)
if 'levels' in sys.argv:
 for k,b in sounds.items():
  print(k,'peak',db(abs(b).max()),'rms',db(np.mean(b*b)**.5))
  if k in ('hall','box'):continue
  vals=np.array([abs(b[i:i+4800]).max() for i in range(0,len(b),4800)])
  print(' '.join('%s:%.0f'%(i/10,db(x)) for i,x in enumerate(vals) if x>0.04*max(vals) and x==max(vals[max(i-1,0):i+2])))
 sys.exit()

def process(b,filt):
 return np.frombuffer(subprocess.check_output([ff,'-loglevel','error','-f','f32le','-ac','2','-ar','48000','-i','-','-af',filt,'-f','f32le','-'],input=b.astype('f4').tobytes()),np.float32).reshape(-1,2).astype(float)
mix=np.zeros((sr*54,2));wet=mix.copy()
def cut(name,a,b,at,level,rate=1,pan=0,send=.4,fadein=.012,fadeout=.087,fx=''):
 x=sounds[name][round(sr*a):round(sr*b)].copy()
 if fx:x=process(x,fx)
 if rate!=1.:
  t=np.arange(0,len(x)-1,rate)
  j=t.astype(int);x=x[j]+(x[j+1]-x[j])*(t-j)[:,None]
 x*=10**(level/20)/np.max(abs(x))
 n=len(x);x*=np.clip(np.minimum(np.arange(n)/(sr*fadein),np.arange(n)[::-1]/(sr*fadeout)),0,1)[:,None]
 x*=np.sqrt([1-pan,1+pan]);st=round(at*sr);length=min(len(mix)-st,len(x))
 mix[st:st+length]+=x[:length];wet[st:st+length]+=send*x[:length]
def clock(at,level,rate=1,pan=-.21):cut('gear',.73,1.7,at,level,rate,pan,.45)
def tick(at,level,rate=1,pan=0):cut('hit',.1,.92,at,level,rate,pan,.74)
def thump(at,level,rate=1,pan=0):cut('hit',4.94,6.24,at,level,rate,pan,.62)
def talk(a,b,at,level):cut('voice',a,b,at,level,1,0,.6,fx='asetrate=54720,aresample=48000,atempo=0.82,highpass=f=480,highpass=f=390,equalizer=f=1100:t=q:w=3:g=5,equalizer=f=2300:t=q:w=4:g=3,lowpass=f=3000,lowpass=f=3250,acompressor=threshold=0.018:ratio=2:attack=2:release=40')
cut('hall',0,54,0,-19,send=0,fadein=1,fadeout=3.4)
cut('step',2.28,7.6,.21,-14,1.03,.07,.3)
cut('step',8.32,10.76,5.21,-18,.98,-.18,.31)
tick(1.28,-12,1.23,.35)
clock(3.72,-13,.78)
cut('servo',.05,1.8,4.53,-20,.71)
tick(6.03,-18,1.19)
clock(6.28,-16,1.03)
cut('invite',0,3.94,6.88,-4,send=.42)
cut('gear',2.16,4.06,10.39,-15,.93)
cut('step',6.12,8.49,11.03,-16,.97)
cut('box',0,20.86,11.61,-13,send=.74,fadeout=.1)
for j,t in enumerate([14.21,14.69,15.19,15.73,16.53,17.19,18.82,19.99,20.69,21.04,24.07,25.39,26.76,27.67,28.27]):
 cut('run',.22,1.16,t-.19,-22+(j%3)*2,1.5+(j%4)*.07,(-1)**j*.16,.4)
clock(18.54,-19,.84)
talk(.23,1.82,18.11,-9)
cut('servo',.5,1.61,19.39,-19,.65)
for t in [21.71,22.11]:tick(t,-10,1.17)
talk(3.06,4.78,22.18,-7)
cut('step',3.2,4.54,24.55,-21)
clock(26.27,-17,.91)
tick(28.43,-12,.78)
talk(6.24,7.89,28.52,-8)
for j,t in enumerate([30.06,30.56,31.01]):
 thump(t,-13+j*2,.98+j*.03)
cut('servo',1.52,10.92,30.59,-10,1.57,.06,.58)
cut('hit',8.12,9.42,31.42,-6,.67)
cut('gear',4.26,8.29,31.51,-16,.95)
cut('step',8.31,11.46,32.92,-12)
talk(9.22,11.64,33.15,-7)
cut('hit',8.06,9.25,36.23,-8,.63)
cut('invite',1.96,3.5,36.76,-8,pan=-.13,send=.8)
for j in range(12):
 t=36.83+.238*j
 cut('step',7.6,8.29,t,-19+.78*j,.94+(j%3)*.16,.21*(-1)**j,.31)
cut('servo',4.32,10.72,37.37,-11,2.5)
cut('step',11.55,13.7,39.49,-5,1.14,pan=.11)
thump(39.71,-3,.71)
cut('hit',4.8,6.2,40.23,-9,.48)
tick(41.33,-14,.87,-.27)
clock(42.02,-21,.71,-.23)
for j,h in enumerate([43.52,44.39,45.26]):tick(h,-16+j*-1,1.26-j*.11,.07)
cut('gear',2.19,3.03,45.71,-23,.62)
talk(14.1,17.23,46.12,-7)
cut('box',20.86,27.2,48.37,-16,send=.77,fadeout=1.4)
tick(51.01,-20,.78)
# Quiet early reflections on both sides and a diffuse mechanical hall tail.
tail=np.zeros_like(wet)
for i,(dt,amp) in enumerate([(.041,.29),(.067,.18),(.096,.14),(.119,.11),(.155,.089),(.208,.066),(.29,.055),(.36,.041),(.421,.032),(.52,.021),(.73,.013)]):
 for ch in range(2):
  n=int((dt+.005*ch*(-1)**i)*sr)
  tail[n:,ch]+=wet[:-n,(i+ch)%2]*amp
mix+=process(tail,'lowpass=f=3850,highpass=f=110')
mix*=np.interp(np.arange(len(mix))/sr,[0,.21,39.86,40.36,41.02,42.1,53.25,54],[0,1,1,.13,.38,1,1,0])[:,None]
mix=.95*np.tanh(mix*1.41)
print('mix',db(abs(mix).max()),db(np.mean(mix**2)**.5))
with wave.open('mix.wav','wb') as f:
 f.setparams((2,2,sr,len(mix),'NONE',''))
 f.writeframes((mix*32767).astype('<i2').tobytes())
