from math import cos,sin,pi,tau
import sculpt as m
m.reset('ghat')
def stack(rings,n,mat,x=0,z=0):
 for j,(y,r) in enumerate(rings):
  row=[m.vert((x+r*sin((i+.5)*tau/n),y,z+r*cos((i+.5)*tau/n)),i/n,y*1.8) for i in range(n)]
  if j:
   for i in range(n):
    a,b,c,d=prev[i-1],prev[i],row[i],row[i-1]
    m.tri(a,b,c,mat);m.tri(a,c,d,mat)
  prev=row
for j in range(7):
 r=1.41-.117*j
 stack([(j*.055-.07,r),(.055*j,r),(.055*j,.002)],4,'stone')
stack([(.329,.69),(1.05,.69),(1.14,.76),(1.17,.81),(1.21,.664)],4,'stone')
for k in range(11):
 r=.655-k*.043
 y=1.21+k*.093
 stack([(y,r),(y+.056,r-.048),(y+.063,r+.006),(y+.093,r-.043)],4,'stone')
for x in [-.37,-.216,.216,.37]:
 stack([(.33,.073),(.44,.083),(.465,.06),(.95,.06),(1.03,.092),(1.06,.091)],8,'stone',x,.49)
stack([(.33,.238),(.889,.238),(.978,.05)],4,'honey',0,.37)
stack([(2.21,.158),(2.27,.208),(2.33,.192),(2.34,.084),(2.46,.03),(2.77,.009)],14,'brass')
m.surface(12,3,lambda u,v:(u*.56,2.74-v*(1-u)*.22-.068*sin(u*4),.07*sin(u*8)),'silk')
for j in range(6):
 for sign in [-1,1]:
  m.ball((sign*.37,.065*j+.032,1-j*.085),(.018,.035,.018),'honey',6,4)
m.f.close()
m.reset('jyoti')
stack([(-.07,.065),(-.041,.127),(.031,.221),(.052,.238),(.068,.235),(.071,.217),(.05,.211),(.036,.001)],40,'copper')
stack([(.045,.235),(.051,.239),(.054,.237)],44,'brass')
stack([(.057,.204),(.057,.002)],36,'oil')
for j in range(32):
 a=j*pi/16
 m.ball((.222*sin(a),.034,.222*cos(a)),(.009,.009,.009),'brass',6,4)
for j in range(15):
 a=tau*j/15
 m.ball((.154*sin(a),.059,.154*cos(a)),(.037,.012,.029),'silk',7,5,a)
m.f.close()
