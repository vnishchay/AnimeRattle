"""Layered mountain topography, scree, scree terraces and snow line."""
import sculpt as m
from math import *
import numpy as np
m.reset('highlands')
for n,base,back,heights in [(144,-29,-18,[(-24,6),(-16,11),(-12,8),(-8,10.5),(-6.1,8.2),(-3.1,11.6),(-1,7),(2,6),(5,10),(9,6),(12,13),(19,6)]),(128,-13,-5,[(-19,8),(-10,6),(-7.4,6.9),(-5,4.5),(-3,2.3),(1,.6),(4,3.8),(7,5.3),(11,6),(19,7)])]:
 h=41;sh=(h+1,n+1)
 x=np.linspace(-1,1,n+1)*(19 if n==144 else 10)
 t=np.linspace(0,1,h+1)[:,None]
 warp=m.fb(sh,6,10)
 ind=x+(.3*warp+.39*np.sin(x*3.4+t*6))*t
 crest=np.interp(ind,*zip(*heights))
 ridges=sum((1-abs(m.fb(sh,j,k)))*v for j,k,v in [(5,17,.7),(9,37,.33),(23,71,.21),(29,127,.116)])
 yy=(crest+ridges+np.sin(ind*5.21)*.19)*(1-t)**1.1-.41
 zz=base+(back-base)*t+1.21*warp+.68*ridges
 xx=ind+.035*m.fb(sh,30,110)
 for j in range(h+1):
  row=[]
  for i in range(n+1):
   y=yy[j,i];z=zz[j,i];a=xx[j,i]
   row.append(m.vert((a,y,z),a*.13+z*.05,y*.19+z*.042))
   if j*i:
    snow=(y>5.9+.65*sin(a*1.7)+.19*sin(a*12)+.26*warp[j,i] and yy[j-1,i]-y<.45)
    mat='ice' if snow else ('granite' if n==144 else 'blue')
    m.tri(prev[i-1],prev[i],row[i],mat)
    m.tri(prev[i-1],row[i],row[i-1],mat)
  prev=row
# irregular partially submerged granite boulders
for side in [-1,1]:
 for j in range(28):
  x=side*m.rng.uniform(2.79 if side<0 else 1.9,6);z=m.rng.uniform(-7,-2.7);size=m.rng.uniform(.19,1.12)
  def rock(u,v):
   a=tau*u;b=pi*v;s=size*(.89+.13*sin(3*a+b)+.07*cos(8*a-b)+.08*sin(11*b))
   return x+s*cos(a)*sin(b),s*cos(b)*.69,z+s*sin(a)*sin(b)
  m.surface(13,7,rock,'shale')
m.f.close()
# Subalpine conifers mark scale at the waterline.
m.reset('cedars')
for j in range(64):
 s=1 if j%2 else -1
 x=s*m.rng.uniform(2.67,5.4);z=m.rng.uniform(-8.25,-4.48)
 h=m.rng.uniform(.8,2.3)
 for k in range(8):
  r=h*(.118-k*.012)
  y=h*(.17+.102*k)
  for i in range(7):
   a=tau*i/7+2*k
   b=a+.83
   p=m.vert((x+r*sin(a),y+r*m.rng.random()*.35,z+r*cos(a)),0,0)
   q=m.vert((x,y+.188*h,z),.5,1)
   u=m.vert((x+r*sin(b),y-r*m.rng.random()*.36,z+r*cos(b)),1,0)
   m.tri(p,q,u,'pine')
m.f.close()
