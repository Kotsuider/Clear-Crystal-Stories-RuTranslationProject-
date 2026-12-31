"""Run from Crystal Stories root with python -B tools/export.py."""
from pathlib import Path as P
import collections as c, sys, re, tempfile, shutil, json, struct
import os
base=P(os.environ.get('CLEAR_ROOT',r'E:\Games\Clear'))
sys.path.insert(0,str(base))
import translate_tool as t
def write(path,content):
 path=P(path)
 if not path.exists():path.write_text(content,encoding='utf8')
 elif path.read_text('utf8')!=content:print('Preserved',path)
def rows(path):
 for line in path.read_text('utf-8-sig').splitlines():
  if re.match(r'^\|\s*\d+\s*\|',line):
   yield [x.strip().replace(r'\|','|') for x in re.split(r'(?<!\\)\|',line)[1:-1]]
def scan(p):
 b=p.read_bytes()
 assert b[:4]==b'\0DLR'
 version,pos,n=struct.unpack_from('<3I',b,4)
 assert version==2
 for i in range(n+1):
  off=pos
  if i==n and b[pos:pos+4] not in (b'\x11\0\0\x12',b'\x17\0\x10\x05',b'\x11\0\0\x21',b'\x5f\0\0\x11'):
   assert pos==len(b) or (p.name=='exit.rld' and b[pos:]==bytes(4))
   break
  op,ni,flag=struct.unpack_from('<HBB',b,pos)
  pos+=4+4*ni
  assert pos<=len(b)
  strings=[]
  for _ in range(flag&15):
   end=b.index(0,pos)
   strings.append((pos,b[pos:end].decode('cp932')))
   pos=end+1
  yield off,op,flag>>4&7,ni,strings,i==n,flag>>7
  if i==n:assert pos==len(b),p
tails=c.Counter()
if __name__=='__main__':
 P('md').mkdir(exist_ok=True)
 names=c.Counter()
 chars=[]
 report=['| RLD | Команд по заголовку | Доп. | Строк |','|---|---:|---:|---:|']
 ops={}
 with tempfile.TemporaryDirectory() as tmp:
  t.export_md('rld',tmp)
  labels=P(tmp)/'SAVE_LABELS.md'
  t.export_save_labels('rld',str(labels))
  write('SAVE_LABELS.md',labels.read_text('utf8').replace('rld_backup','rld'))
  for p in sorted(P('rld').glob('*.rld')):
   expected=[]
   count=extra=0
   for off,o,v,ni,s,tail,hi in scan(p):
    count+=1
    extra+=tail
    shape=(o,v,ni,len(s),hi)
    key='%02X/%d/%d/%d/%d'%shape
    r=ops.setdefault(key,dict(n=0,files=set(),example=f'{p.name} @ 0x{off:08X}',sections=c.Counter()))
    r['n']+=1
    r['files'].add(p.name)
    r['sections'][str([[len(z.split(',')) for z in x.split(';')] for _,x in s])]+=1
    if o==28:
     assert len(s)>=2
     names[s[0][1]]+=1
     expected.append((s[1][0],s[0][1],s[1][1]))
    if o==21:expected.extend((a,'SYS',x) for a,x in s)
    if o==48:chars.append(f'| {p.name} | 0x{s[0][0]:08X} | {s[0][1]} |')
   report.append(f'| {p.name} | {count-extra} | {extra} | {len(expected)} |')
   if not expected:continue
   dest=P('md')/(p.stem+'.md')
   write(dest,(P(tmp)/dest.name).read_text('utf8'))
   actual=list(rows(dest))
   assert len(actual)==len(expected),p
   for i,((addr,sp,txt),(num,offset,speaker,jp,ru)) in enumerate(zip(expected,actual),1):
    assert (i,addr,txt.replace('\n','[n]').strip())==(int(num),int(offset,16),jp),(p,i)
    if not ru and sp.strip()!=speaker:print('Edited speaker',p,i)
 for r in ops.values():r['files']=sorted(r['files'])
 P('reports/ops.json').write_text(json.dumps(ops,indent=1))
 P('reports/scripts.md').write_text('\n'.join(report)+'\n','utf8')
 print('tails',tails,'names',len(names),'ops',len(ops),flush=True)
 mapping=c.defaultdict(c.Counter)
 for md in sorted((base/'md').glob('*.md')):
  p=base/'rld_backup'/(md.stem+'.rld')
  if not p.exists():continue
  ref={e['offset']:e for e in t.parse_rld_file(p)}
  for row in rows(md):
   if len(row)!=5:continue
   _,addr,sp,jp,ru=row
   e=ref.get(int(addr,16))
   if e and e['speaker'] in names and jp==e['orig'].strip() and sp!=e['speaker'] and sp:
    mapping[e['speaker']][sp]+=1
 lines=['# Имена и обозначения говорящих','','Варианты из Clear сверены по сценарию, смещению и японской строке. Число в скобках показывает частоту в Clear. Прочерк означает отсутствие соответствия.','','| Оригинал | Строк в дополнении | Варианты в Clear |','|---|---:|---|']
 for sp,n in names.most_common():
  ru=', '.join(f'{k} ({v})' for k,v in mapping[sp].most_common()) or '—'
  if sp=='記述':ru='Повествование, оставить 記述'
  lines.append(f'| {sp} | {n} | {ru} |')
 write('NAMES.md','\n'.join(lines+['','## Создание персонажей (0x30)','','Смещения указывают на начало параметров. Имена внутри команды могут служить идентификаторами.','','| Файл | Смещение | Параметры |','|---|---|---|']+chars)+'\n')

