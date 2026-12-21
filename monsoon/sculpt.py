"""Offline mesh & linear-albedo authoring for AnimeRattle. No frame rendering."""
from math import *
from pathlib import Path
import os,struct
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import zoom
os.chdir(Path(__file__).resolve().parent)
rng=np.random.default_rng(5438)
def fb(shape,ny,nx):
 return zoom(rng.standard_normal((ny,nx)).astype('f'),(shape[0]/ny,shape[1]/nx),order=3)
def arx(name,c):
 h,w=c.shape[:2]
 a=np.empty((h,w,4),'uint8')
 a[:,:,:3]=np.clip(c,0,255);a[:,:,3]=255
 Path(name+'.arx').write_bytes(struct.pack('<4sII',b'ARX1',w,h)+a.tobytes())
def tex(name,n,m,base,foil,size=1024):
 y,x=np.mgrid[:size,:size].astype('f')/size
 grain=fb(y.shape,88,91)*.061+fb(y.shape,407,438)*.034
 blot=fb(y.shape,15,13)
 u=x*n+.056*blot;v=y*m+.1*fb(y.shape,11,14)
 # Rounded, staggered scutes with a raised keel and a darker trailing lip.
 best=np.full_like(x,4)
 for j in [-1,0,1]:
  row=np.floor(v)+j
  dx=(u+.5*row)%1-.5;dy=(v-row-.47)
  dist=(abs(dx*2)**1.65+abs(dy*1.58)**1.65)**(1/1.65)
  weight=np.sin((np.floor(u+.5*row)-row*.5)*356.12+row*213.1)*.12
  sel=dist<best
  if j==-1:xx,yy,wt=dx,dy,weight
  else:xx,yy,wt=[np.where(sel,a,b) for a,b in [(dx,xx),(dy,yy),(weight,wt)]]
  best=np.minimum(best,dist)
 fac=.46+.6*np.clip((1.03-best)*8,0,1)+wt+.12*blot+.25*yy+.13*np.exp(-80*xx**2)+grain
 rim=np.clip((best-.67)*4,0,1)*np.clip(1-best*1.04,0,1)*5
 pat=np.clip(.05+.085*blot+.055*np.sin(43*y+6*np.sin(x*13))+rim*.55+np.maximum(wt-.1,0)*5,0,1)
 if name=='mantle':
  f=abs(x-.5)
  # Pale spectacle markings on both sides of the throat.
  ring=np.sqrt(((f-.159)/.045)**2+((y-.345)/.093)**2)
  pat=np.maximum(pat,np.clip(1.25-np.abs(ring-1)*5,0,1))
  pat+=.225*np.clip(np.sin(y*228+x*17+blot*.85),0,1)
  pat+=.3*np.clip(1-abs(ring-1.4)*14,0,1)
  fac*=1-.59*np.clip((.85-ring)*6,0,1)
 c=np.array(base)+(np.array(foil)-base)*pat[:,:,None]
 arx(name,c*fac[:,:,None])
def earth():
 y,x=np.mgrid[:1024,:1024].astype('f')/1024
 n=sum(fb(y.shape,i,i)*i**(-.24) for i in (7,17,38,77,200,456))
 arx('scree',(np.clip(1+.43*n+.22*np.sin(183*y+12*n+12*x),.16,1.8))[:,:,None]*[145,145,148])
def dawn():
 y,x=np.mgrid[:768,:1920].astype('f')/np.array([768,1920],dtype='f')[:,None,None]
 z=(1-y)*.62-.04;az=(x-.5)*1.55
 d=np.sqrt((az+.134)**2+(z-.32)**2)
 n=sum(fb(y.shape,i,i*2)*i**(-.32) for i in (6,15,35,70,147,313))
 clouds=np.clip(.59+n*.57+np.sin(z*67+az*6)*.22,0,1)
 light=np.exp(-3*d)
 c=np.array([23,48,69])+np.clip(.8-z,0,1)[:,:,None]*[82,62,47]+light[:,:,None]*[123,53,4]
 c+=clouds[:,:,None]*(np.array([7,5,4])+light[:,:,None]*[74,44,17])
 c+=(np.exp(-16*d)*.8+np.clip((.031-d)*870,0,1))[:,:,None]*[123,122,94]
 arx('morning',c)
def reset(name):
 global f,idx,mat
 idx=0;mat=''
 f=open(name+'.obj','w');print('mtllib '+name+'.mtl',file=f)
def vert(p,u,v):
 global idx
 idx+=1
 f.write('v %.6f %.6f %.6f\nvt %.6f %.6f\n'%(*p,u,1-v))
 return idx
def tri(a,b,c,m):
 global mat
 if mat!=m:f.write('usemtl '+m+'\n');mat=m
 f.write(f'f {a}/{a} {b}/{b} {c}/{c}\n')
def surface(w,h,fn,material):
 for j in range(h+1):
  row=[]
  for i in range(w+1):
   u=i/w;v=j/h
   xyz=fn(u,v)
   if fn.__name__=='face':
    a,b,c=xyz
    az=atan2(a,c+.08)
    row.append(vert(xyz,.50+az*.15,.13+.81*v))
   else:row.append(vert(xyz,u,v))
   if j*i:
    m=material((i-.5)/w,(j-.5)/h) if callable(material) else material
    a,b,c,d=prev[i-1],prev[i],row[i],row[i-1]
    tri(a,b,c,m);tri(a,c,d,m)
  prev=row
def ball(o,r,m,w=18,h=10,ang=0):
 def pos(u,v):
  a=(u-.5)*tau;b=pi*v
  x=r[0]*sin(a)*sin(b);z=r[2]*cos(a)*sin(b)
  return o[0]+x*cos(ang)+z*sin(ang),o[1]+r[1]*cos(b),o[2]+z*cos(ang)-x*sin(ang)
 surface(w,h,pos,m)
def curve(points):
 p=np.array(points)
 return PchipInterpolator(p[:,0],p[:,1:],axis=0)
def serpent():
 reset('ketu')
 # y, lateral spread, rib thickness, spine depth
 profile=curve([(-3.98,.42,.37,.92),(-3.35,.376,.35,.35),(-2.82,.326,.333,-.13),(-2.28,.299,.295,-.41),(-1.91,.357,.255,-.57),(-1.53,.653,.22,-.605),(-1.03,1.063,.19,-.53),(-.59,1.18,.181,-.445),(-.24,1.047,.19,-.34),(-.028,.76,.21,-.268),(.129,.415,.178,-.188),(.20,.04,.057,-.137)])
 def hood(u,v):
  y=.2-v*4.18;w,h,z=profile(y)
  a=(u-.5)*tau;k=sin(a)
  ribs=.008*sin(40*y-8*k*k)*k*k
  z+=h*cos(a)+.152*k*k*w+(.17*exp(-14*k*k)+ribs)*cos(a)*w
  return k*w,y,z
 surface(104,79,hood,'hood')
 # overlapping anterior belly plates
 def belly(u,v):
  y=-.121-3.48*v;w,h,z=profile(y)
  t=u*2-1;bw=min(w*.89,.275+.103*exp(-((y+.62)/.83)**2))
  k=t*bw/w
  x=t*bw
  z+=sqrt(1-k*k)*(h+.17*exp(-14*k*k)*w)+.152*k*k*w
  z+=.018+.038*(1-t*t)+.012*sin(v*2*pi*30)
  return x,y+.036*t*t,z
 surface(20,150,belly,lambda u,v:'edge' if abs(u-.5)>.45 else ('seam' if v*30%1>.8 else 'throat'))
 # Cross sections of the skull, with heavy supraocular plates and a blunt rostrum.
 skull=curve([(-.39,.011,-.135,-.01),(-.25,.34,-.241,.145),(.012,.494,-.223,.258),(.27,.488,-.23,.277),(.48,.415,-.204,.228),(.675,.353,-.181,.151),(.884,.286,-.15,.115),(.974,.187,-.136,.067),(1.006,.006,-.114,-.058)])
 # The head is a stack of closed horizontal rings. The lip crease passes
 # through the rostral shield without a second mesh or open jaw seam.
 sections=curve([(0,.01,.012,.281),(.068,.412,.48,.262),(.15,.65,.708,.221),(.23,.836,.891,.156),(.33,.962,.97,.079),(.44,1,1,.012),(.52,.997,.999,-.035),(.58,.982,.992,-.082),(.61,.957,.986,-.096),(.628,.923,.96,-.107),(.64,.944,.974,-.115),(.69,.958,.98,-.148),(.792,.858,.921,-.207),(.916,.609,.713,-.261),(1,.002,.001,-.284)])
 def face(u,v):
  a=(u-.5)*tau;rx,rz,y=sections(v)
  z=.265+(.76 if cos(a)>0 else .686)*cos(a)*rz
  x=.514*rx*sin(a)*(1-.215*max(0,cos(a))+.085*max(0,-cos(a)))
  y-=.106*(1-cos(a))*.5+.019*sin(a)**2
  y+=.013*cos(a*4)*sin(pi*v)+.026*exp(-((z-.454)/.154)**2)*sin(a)**4
  return x,y,z
 def facial_mat(u,v):
  if .605<v<.65:return 'black'
  if v>.65:return 'jaw'
  if v>.526:return 'lip'
  return 'head'
 surface(92,67,face,facial_mat)
 for side in [-1,1]:
  ang=side*.974
  def offset(p,d):return (p[0]+d*sin(ang),p[1],p[2]+d*cos(ang))
  p=(side*.432,.037,.515)
  ball(p,(.106,.102,.043),'orbit',24,14,ang)
  ball(offset(p,.018),(.092,.092,.054),'ebony',24,16,ang)
  def iris(u,v):
   a=u*tau;r=.00001+.07*v
   d=.083-.024*v*v
   return p[0]+sin(ang)*d+r*cos(a)*cos(ang),p[1]+r*sin(a),p[2]+cos(ang)*d-r*cos(a)*sin(ang)
  surface(80,14,iris,'eye')
  q=offset(p,.085)
  ball((q[0]-.007,q[1]+.025,q[2]+.005),(.006,.005,.006),'glint',10,6)
  ball((side*.246,.018,.863),(.038,.024,.022),'orbit',14,7,.81*side)
  ball((side*.253,.024,.873),(.024,.014,.021),'black',12,7,.81*side)
 # beaten gold brow setting and garnet
 ball((0,.251,.509),(.055,.023,.105),'gold',20,12)
 ball((0,.268,.509),(.041,.022,.086),'garnet',12,8)
 # Forked tongue modelled extended. Rattle controls the flick and retraction.
 for side in [0,-1,1]:
  def tongue(u,v):
   k=.59*v if side==0 else .59+.41*v
   r=.022-.014*k if side==0 else .011*(1-.945*v)
   x=0 if side==0 else side*(.004+.082*v**1.32)
   return x+r*cos(tau*u),-.098-.19*k**1.65+r*sin(tau*u)*.71,.984+.56*k
  surface(10,19,tongue,'taste')
 f.close()
def details():
 v,u=np.mgrid[:512,:1024].astype('f')/np.array([512,1024],dtype='f')[:,None,None]
 iris=np.clip((v-.565-.032*fb(v.shape,4,60))*19,0,1)*np.clip((.997-v)*8,0,1)
 grain=fb(v.shape,6,145)*.13+fb(v.shape,8,310)*.09
 arx('iris',np.array([3,2,1])+iris[:,:,None]*(1.06+grain-.33*v+.18*np.sin(6*pi*v))[:,:,None]*[245,154,62])
 a=fb(u.shape,28,89)*.088+fb(u.shape,60,190)*.065+fb(u.shape,133,460)*.05
 arx('ivory',(1.0+a-.26*abs(2*u-1)+.059*np.sin(v*188.4956))[:,:,None]*[211,160,95])
 cells=np.mod(42*u+.041*np.sin(v*39),1.)
 line=np.clip(np.minimum(cells,1-cells)*16,0,1)
 arx('labial',(1+a*.66-.56*(1-line)*np.clip(2-v*1.94,0,1))[:,:,None]*[189,134,72])
if __name__=='__main__':
 tex('mantle',95,73,[47,70,73],[211,141,62],1536)
 tex('shield',75,11,[61,63,48],[205,157,74])
 details()
 dawn();earth();serpent()
