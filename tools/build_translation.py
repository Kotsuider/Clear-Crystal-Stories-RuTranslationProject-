"""Run python -B tools/build_translation.py from ClearCrystalStories. Uses Clear's translate_tool via export.py."""
from export import P, rows, scan, t
import tempfile, os

def encode(text, label=False):
    if not label:
        text = t.auto_wrap_text(text.replace('[n]', '\n'), max_chars=53)
    # ASCII ; and = are reserved for Ы and Э. Keep music notes in Shift-JIS.
    text = text.replace(';', '；').replace('=', '＝')
    return t.apply_ru_f(text).encode('cp932')

def main():
    names = {}
    for line in P('packages_clear/reference/speakers.md').read_text('utf8').splitlines():
        cells = [v.strip() for v in line.strip('|').split('|')]
        if len(cells)==4 and cells[-1].isdigit():
            names[cells[0]] = cells[1]
    labels = t.load_save_label_replacements('SAVE_LABELS.md','rld')
    dest = P('translation/rld')
    dest.mkdir(parents=True,exist_ok=True)
    count = speakers = 0
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = P(tmp)
        for src in sorted(P('rld').glob('*.rld')):
            patches = {k:encode(v, True) for k,v in labels.get(src.name,{}).items()}
            md = P('md')/(src.stem+'.md')
            table = list(rows(md)) if md.exists() else []
            ops = [s for _,op,_,_,s,_,_ in scan(src) if op==28]
            for i,(fields,strings) in enumerate(zip(table,ops,strict=True),1):
                num,offset,sp,jp,ru = fields
                (a,name),(b,text) = strings[:2]
                if (int(num),int(offset,16),sp,jp)!=(i,b,name.strip(),text.replace('\n','[n]').strip()) or not ru:
                    raise ValueError((src,i))
                patches[b] = encode(ru)
                count += 1
                if sp!='記述':
                    patches[a] = encode(names[sp])
                    speakers += 1
            if not patches:
                continue
            data = src.read_bytes()
            out = bytearray()
            pos = 0
            for off,value in sorted(patches.items()):
                if off<pos or not value or b'\0' in value:
                    raise ValueError((src,off))
                out.extend(data[pos:off])
                out.extend(value+b'\0')
                pos = data.index(0,off)+1
            out.extend(data[pos:])
            result = stage/src.name
            result.write_bytes(out)
            for before,after in zip(scan(src),scan(result),strict=True):
                if before[1:4]!=after[1:4] or before[5:]!=after[5:]:
                    raise ValueError((src,before[0]))
                for (off,old),(addr,new) in zip(before[4],after[4],strict=True):
                    original = data[off:data.index(0,off)]
                    start = off
                    if before[1:3]==(5,1) and original.count(b',')>=4:
                        start += len(original)-len(original.split(b',',4)[4])
                    expected = data[off:start]+patches.pop(start,original[start-off:])
                    if out[addr:out.index(0,addr)]!=expected:
                        raise ValueError((src,off,addr))
            if patches:
                raise ValueError(src)
        files = list(stage.glob('*.rld'))
        if (count,speakers,len(files))!=(18026,10013,130):
            raise ValueError((count,speakers,len(files)))
        import build_menu
        import build_graphics
        build_graphics.install()
        build_menu.install()
        for f in files:
            target = dest/f.name
            expected = f.read_bytes()
            if target.exists() and target.read_bytes()==expected:
                continue
            os.replace(f,target)
            if target.read_bytes()!=expected:
                raise IOError(target)
        print(len(files), 'RLD,',count,'lines,',speakers,'speakers,',sum(map(len,labels.values())),'save labels')
if __name__=='__main__':
    main()
    import subprocess
    from pathlib import Path
    subprocess.run(['cmd.exe', '/d', '/c', 'Обновить_Манифест.bat'], cwd=Path(__file__).resolve().parents[1], check=True)
