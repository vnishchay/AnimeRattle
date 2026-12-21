"""Decode the finished benchmark and report timing and frame-to-frame changes."""
import json
import subprocess as sp
from pathlib import Path
from statistics import median
import sys
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parent/'tools'))
from frame_qa import build_contact_sheet
from PIL import Image,ImageChops,ImageStat
video=folder/'First-Light.mp4'
streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',video]))['streams']
v,a=streams
assert (v['width'],v['height'],v['avg_frame_rate'])==(1080,1920,'24/1')
assert (v['nb_frames'],a['codec_name'])==('120','aac')
assert all(float(s['start_time'])==0 and abs(float(s['duration'])-5)<.001 for s in streams)
sp.run(['ffmpeg','-v','error','-xerror','-i',video,'-f','null','-'],check=True)
raw=sp.check_output(['ffmpeg','-v','error','-i',video,'-vf','scale=216:384:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'])
stride=216*384*3
assert len(raw)==120*stride
frames=[Image.frombytes('RGB',(216,384),raw[i:i+stride]) for i in range(0,len(raw),stride)]
change=[ImageStat.Stat(ImageChops.difference(x,y).convert('L')).mean[0] for x,y in zip(frames,frames[1:])]
assert min(change)>0
print('Frame difference min/median/max',min(change),median(change),max(change),'largest at',change.index(max(change))+1)
import tempfile
with tempfile.TemporaryDirectory() as tmp:
 paths=[];labels=[]
 for n in (0,11,24,36,48,60,66,71,75,80,87,94,106,119):
  paths.append(Path(tmp)/f'{n}.png');labels.append(f'{n/24:.2f} s')
  frames[n].save(paths[-1])
 build_contact_sheet(paths,folder/'Continuity.jpg',labels,7)
