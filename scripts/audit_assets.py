"""Validate the offline asset library against the supplied source manifests."""
import argparse,hashlib,io,gzip,json
from pathlib import Path
A=Path(__file__).resolve().parents[1]/'assets'
def fetch(name):return json.loads((A/name).read_text(encoding='utf-8-sig'))
def git_blob(path,expected,size=None):
    b=path.read_bytes()
    if size is not None:assert len(b)==size,(path,size,len(b))
    blob=b'blob '+str(len(b)).encode()+b'\0'+b
    actual=hashlib.sha1(blob).hexdigest()
    assert actual==expected,(path,expected,actual)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check():
    for face in fetch('fonts/sources.json'):git_blob(A/'fonts'/face['name'],face['sha'])
    instruments=fetch('sfz-sources.json')
    for key,src in instruments.items():
        for path,size,blob in src['entries']:
            git_blob(A/'instruments'/key/path,blob,size)
        print(key,src['sha'],len(src['entries']),'files')
    for p in (A/'people').glob('*.gz'):
        with gzip.open(p) as f:assert len(f.read())>0
    raw=fetch('originals.json')
    for item in raw:
        path=A/item['path']
        assert path.is_file() and digest(path)==item['sha256'],item
    import numpy as np
    with np.load(A/'Heads.npz',allow_pickle=False) as data:
        assert len(data['vertices'])>3805
        for k in data.files:assert np.isfinite(data[k]).all(),k
    from PIL import Image
    cast=fetch('cast-files.json')['files']
    for item in cast:
        path=A/item['path']
        assert path.resolve().is_relative_to(A.resolve()) and path.is_file()
        assert path.stat().st_size==item['size'] and digest(path)==item['sha256'],item
        if path.suffix.lower() in {'.png','.jpg'}:
            with Image.open(path) as picture:picture.verify()
        elif path.suffix=='.npz':
            with np.load(path,allow_pickle=False) as src:
                for k in src.files:
                    x=src[k]
                    if x.dtype.kind in 'uif':assert np.isfinite(x).all(),(path,k)
    faces={q.stem for q in (A/'portraits').glob('Northbank_*.png')}
    assert faces=={'Northbank_'+l for l in 'ABCDEFG'}
    assert len(fetch('portraits/detail.json'))>100
    print(len(cast),'cast files verified.')
    print('Local source data, fonts and sound samples verified.')
if __name__=='__main__':check()
