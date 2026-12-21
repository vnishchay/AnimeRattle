"""Short temple bell, moving water and a breath, through AnimeRattle audio."""
import sys,math,random
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'tools'))
from transcript_to_short import SR,write_wav,add_sfx
rng=random.Random(8923)
out=[0.]*(5*SR)
last=low=air=0.
partials=[(294, .21,1.82),(586,.15,1.38),(589,.069,1.58),(818,.072,1.02),(1203,.026,.74),(1760,.018,.86),(2290,.022,.38)]
for i in range(len(out)):
 t=i/SR
 a=rng.uniform(-1,1)
 low+=.024*(a-low);air+=.36*(a-air)
 hiss=math.exp(-((t-3.06)/.27)**2)
 x=low*(.221+.045*math.sin(6*t))+(a-air)*(.008+.058*hiss)
 for onset,amp in ((.15,1),(2.52,.22)):
  u=t-onset
  if u>0:
   x+=amp*min(1,u/.008)*sum(m*math.exp(-u/tau)*math.sin(math.tau*f*u) for f,m,tau in partials)
 x+=.078*math.sin(math.tau*73.5*t)*(.7+.3*math.sin(2.4*t))+.044*math.sin(math.tau*110.1*t)
 out[i]=x*min(1,t/.12,(5-t)/.57)
for _ in range(57):
 onset=rng.randrange(187000);freq=rng.uniform(361,1430)
 for k in range(3370):
  u=k/SR
  out[onset+k]+=.017*math.sin(math.tau*freq*u*(1+3*u))*math.exp(-u*49)
add_sfx(out,2.69,'whoosh',.135)
write_wav(root/'lake.wav',[.86*x/maxamp for maxamp in [max(map(abs,out))] for x in out])
