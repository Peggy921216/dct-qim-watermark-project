import json,sys,platform
from importlib.metadata import version,PackageNotFoundError
from pathlib import Path
packages={}
for x in ['numpy','scipy','Pillow','matplotlib']:
 try:packages[x]=version(x)
 except PackageNotFoundError:packages[x]='NOT INSTALLED'
p=Path('verification/local_environment.json');p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'machine':platform.machine(),'processor':platform.processor(),'packages':packages},ensure_ascii=False,indent=2),encoding='utf-8')
print(p)
