"""Pack non-menu Drafts PNGs with the original Crystal Stories GYU formats."""
import re
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from export import base
import gyu_converter as gyu

UI = Path('UI_Translation')
DEST = Path('translation')


def sources():
    index = (UI/'INDEX.md').read_text('utf8')
    for key, filename in re.findall(r'\[([\w_]+)\].*?\| (res/.*?gyu) ', index):
        png = UI/'Drafts'/(key+'.png')
        if png.exists() and not key.startswith(('05_00','05_01')):
            yield Path(filename), png


def palette(images, size):
    # Exclude invisible matte colors from the histogram.
    samples = np.concatenate([a[a[:,:,3]>0,:3] for a in images])
    colors = np.unique(samples, axis=0)
    if len(colors)>size:
        # Give rare edges and shadows enough weight alongside solid backgrounds.
        if size>100:
            samples = np.vstack([samples,np.tile(colors,(max(1,len(samples)//len(colors)),1))])
        quant = Image.fromarray(samples.reshape(-1,1,3)).quantize(colors=size)
        colors = np.array(quant.getpalette(), dtype=np.uint8).reshape(-1,3)
    return [tuple(map(int,c)) for c in colors] + [(0,0,0)]*(size-len(colors))


def encode(src, image, colors, info):
    rgba = image.copy()
    alpha = rgba[:,:,3]
    if info['flags']==1:
        # The converter floors to 0..16. Pick the nearest decoded level first.
        levels = np.minimum((alpha.astype(int)+8)//16,16)
        alpha[:] = (levels*255+15)//16
        expected = np.minimum(levels*16,255)
    else:
        expected = alpha
    info['palette'] = colors
    h,w = alpha.shape
    data = gyu.encode_gyu(rgba.tobytes(), w, h, template_info=info)
    x,y,raw,meta = gyu.decode_gyu(data,src.name)
    if (x,y)!=(w,h) or any(meta[k]!=info[k] for k in ('flags','type','depth','pal_len')):
        raise ValueError(src)
    decoded = np.frombuffer(raw,np.uint8).reshape(image.shape)
    if not np.array_equal(decoded[:,:,3],expected):
        raise ValueError(f'Alpha mismatch: {src}')
    diff = np.abs(decoded[:,:,:3].astype(int)-image[:,:,:3])
    error = float(diff[image[:,:,3]>0].mean())
    if src.stem=='04_025':
        # Volume controls use fixed palette slots. RGB round trips alone cannot
        # detect a reordered palette (e.g. slot 255 must stay white).
        if data[36:36+1024]!=src.read_bytes()[36:36+1024]:
            raise ValueError('Sound settings palette was reordered')
    if error>5:
        raise ValueError((src,error))
    print(src.stem, 'mean RGB error', round(error,3))
    return data


def install(force=False):
    files = dict(sources())
    if len(files)!=20:
        raise ValueError('Expected 20 non-menu graphics in Drafts')
    pending = set()
    for src,png in files.items():
        target = DEST/src
        if (force or not target.exists() or target.stat().st_mtime_ns<png.stat().st_mtime_ns
                or (src.stem=='04_025' and target.read_bytes()[36:1060]!=src.read_bytes()[36:1060])
                or target.read_bytes()[12:16]!=src.read_bytes()[12:16]):
            pending.add(src)
    stories = {p for p in files if p.stem.startswith('05_02')}
    if pending & stories:
        pending.update(stories)
    if not pending:
        return
    images = {p:np.asarray(Image.open(files[p]).convert('RGBA')) for p in sorted(pending)}
    # Parent and strips share colors so hovering does not recolor a normal frame.
    shared = None
    if pending & stories:
        # The small Back strip is the only source of saturated cyan.
        back = next(p for p in stories if p.stem=='05_026')
        shared = palette([images[p] for p in sorted(stories-{back})],227)
        shared += palette([images[back]],28)
    with tempfile.TemporaryDirectory(dir=DEST) as tmp:
        stage = Path(tmp)
        for src,image in images.items():
            w,h,_,info = gyu.decode_gyu(src.read_bytes(),src.name)
            if image.shape!=(h,w,4) or info['depth']!=8 or info['flags'] not in (1,3):
                raise ValueError(src)
            if src.stem=='04_025':
                colors = info['palette']
            else:
                colors = shared if src in stories else palette([image],info['pal_len'])
            data = encode(src,image,colors,info)
            (stage/src).parent.mkdir(parents=True,exist_ok=True)
            (stage/src).write_bytes(data)
        for src in images:
            (DEST/src).parent.mkdir(parents=True,exist_ok=True)
            (stage/src).replace(DEST/src)


if __name__=='__main__':
    install(force=True)
    import subprocess
    from pathlib import Path
    subprocess.run(['cmd.exe', '/d', '/c', 'Обновить_Манифест.bat'], cwd=Path(__file__).resolve().parents[1], check=True)
