"""Build the local editable scene archive, including its precomputed assets."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
base=Path(__file__).resolve().parent
target=base/'First-Light-source.zip'
with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(base.iterdir()):
  if p.is_file() and p.suffix in ('.md','.py','.rt','.sh','.mtl','.obj','.arx','.wav','.sha256'):
   z.write(p,'monsoon/'+p.name)
with ZipFile(target) as z:
 assert z.testzip() is None
 print('Verified',len(z.namelist()),'source and asset files')
