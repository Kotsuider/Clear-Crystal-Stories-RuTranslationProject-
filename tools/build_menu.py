"""Rebuild the widened title and extra menus from exported PNGs and original RLDs."""
from export import P, scan
from PIL import Image
import gyu_converter as gyu
import tempfile

ROOT = P('res/g/sy/05')
WIDTH = 304
X = 130 - (WIDTH - 152) // 2


def position(stage, name, parent):
    src = P('rld') / name
    data = src.read_bytes()
    ops = list(scan(src))
    [(offset, command)] = [s for _, op, v, _, strings, *_ in ops
                           if (op, v) == (0x5e, 4) for s in strings
                           if s[1].startswith('2,600,0,0,130,100,') and
                           s[1].split(',')[20] == str(parent)]
    original = command.encode('cp932')
    changed = original.replace(b',130,100,', f',{X},100,'.encode(), 1)
    out = stage / src
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data[:offset] + changed + data[offset+len(original):])
    # Only the layer origin changes. All button offsets stay local to layer 600.
    def commands(path):
        return [(op,v,n,[s for _,s in strings],tail,flag)
                for _,op,v,n,strings,tail,flag in scan(path)]
    expected = commands(src)
    for _,_,_,strings,_,_ in expected:
        if command in strings:
            strings[strings.index(command)] = changed.decode('cp932')
    if commands(out) != expected:
        raise ValueError(src)


def build(stage):
    for name, first, count in [('title.rld', 2, 5), ('extra.rld', 11, 3)]:
        files = [ROOT / f'05_{i:03}.gyu' for i in range(first, first+count+1)]
        position(stage, name, files[0])
        images = [Image.open(P('UI_Translation/Drafts') / (p.stem+'.png')).convert('RGBA')
                  for p in files]
        # Keep all normal colors exact and use the same palette for each state.
        colors = sorted(c for _,c in images[0].convert('RGB').getcolors(252))
        hover = Image.new('RGB', (WIDTH, count*68))
        for i, strip in enumerate(images[1:]):
            if strip.crop((0,0,WIDTH,68)).tobytes() != images[0].crop((0,i*68,WIDTH,i*68+68)).tobytes():
                raise ValueError(f'Normal state differs from parent: {files[i+1]}')
            hover.paste(strip.crop((WIDTH,0,2*WIDTH,68)), (0,i*68))
        colors.extend([(255,255,255), (190,190,190)])
        pal = hover.quantize(colors=255-len(colors)).getpalette()
        colors.extend(zip(pal[::3],pal[1::3],pal[2::3]))
        colors.extend([(0,0,0)]*(255-len(colors)))
        for src,img in zip(files,images):
            w,h,_,info = gyu.decode_gyu(src.read_bytes(),src.name)
            if (w*2,h)!=img.size or (info['depth'],info['flags'],len(info['palette']))!=(8,3,255):
                raise ValueError(src)
            info['palette'] = colors
            raw = gyu.encode_gyu(img.tobytes(),*img.size,template_info=info)
            w,h,rgba,meta = gyu.decode_gyu(raw,src.name)
            check = Image.frombytes('RGBA',(w,h),rgba)
            if (check.size!=img.size or meta['depth']!=8 or meta['flags']!=3 or
                check.getchannel('A').tobytes()!=img.getchannel('A').tobytes() or
                check.crop((0,0,WIDTH,h)).tobytes()!=img.crop((0,0,WIDTH,h)).tobytes()):
                raise ValueError(f'Menu round trip failed: {src}')
            target = stage / src
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)


def install():
    dest = P('translation')
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        stage = P(tmp)
        build(stage)
        for f in stage.rglob('*.*'):
            target = dest / f.relative_to(stage)
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists() or f.read_bytes() != target.read_bytes():
                f.replace(target)
    print('Updated title.rld, extra.rld and 10 indexed menu GYUs')


if __name__ == '__main__':
    install()
    import subprocess
    from pathlib import Path
    subprocess.run(['cmd.exe', '/d', '/c', 'Обновить_Манифест.bat'], cwd=Path(__file__).resolve().parents[1], check=True)
