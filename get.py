import json,io,os,urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
os.makedirs('covers',exist_ok=True)
def f(a):
    s,u=a
    for t in range(3):
        try:
            im=Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read())).convert('RGB')
            z=im.size; im.thumbnail((520,800),Image.LANCZOS); im.save(f'covers/{s}.webp',quality=80,method=6); return s,z
        except Exception as e: err=str(e)
    return s,err
r=dict(ThreadPoolExecutor(8).map(f,json.load(open('urls.json')).items())); json.dump(r,open('covers/log.json','w'))
