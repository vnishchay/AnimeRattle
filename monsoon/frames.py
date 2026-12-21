"""Checkpoint the native renderer's RGB output for interruptible production jobs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,os,subprocess as sp
from hashlib import sha256
base=Path(__file__).resolve().parent
os.chdir(base.parent)
exe=Path(sys.argv[1]).resolve()
folder=Path(sys.argv[2]).resolve()
folder.mkdir(parents=True,exist_ok=True)
start,end=map(int,sys.argv[3:5])
signature=sha256(exe.read_bytes()+(base/'assets.sha256').read_bytes()).hexdigest()
tag=folder/'signature'
if tag.exists() and tag.read_text()!=signature:raise SystemExit('Renderer or assets differ. Use a new frame cache.')
tag.write_text(signature)
def frame(n):return folder/f'{n:03d}.rgb'
def one(n):
 dest=frame(n)
 if dest.is_file() and dest.stat().st_size==6220800:return
 part=dest.with_suffix('.part')
 with part.open('wb') as stream:
  sp.run([exe],env=dict(os.environ,AR_FRAME=str(n),AR_FPS='24',AR_WIDTH='1080',AR_HEIGHT='1920',AR_SPP='4',AR_THREADS='1'),stdout=stream,check=True)
 assert part.stat().st_size==6220800
 part.replace(dest)
with ThreadPoolExecutor(int(os.getenv('WORKERS','9'))) as pool:list(pool.map(one,range(start,end)))
print(len(list(folder.glob('*.rgb'))),'native frames complete',flush=True)
if all(frame(n).exists() for n in range(120)):
 with sp.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-i',base/'lake.wav','-vf','setsar=1','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',base/'First-Light.mp4'],stdin=sp.PIPE) as enc:
  for n in range(120):enc.stdin.write(frame(n).read_bytes())
  enc.stdin.close()
  assert enc.wait()==0
