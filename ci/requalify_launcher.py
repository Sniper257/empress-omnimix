#!/usr/bin/env python3
"""Refresh ci/launcher-resources.json after a reviewed launcher source change.

WORK is a build_builder work directory whose launcher templates failed qualification; SPANS holds the retail
resource sources the recipes copy (each span's source bytes, in recipe order, without repeats)."""
from pathlib import Path
import argparse,hashlib,json,struct,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tools/release'))
from iso_launcher import fill,load_segments,pack,verify_packed

def sha(b):return hashlib.sha256(b).hexdigest()

def requalify(work,spans_file):
 specs=json.loads((HERE/'launcher-resources.json').read_bytes());pool=Path(spans_file).read_bytes();sources={}
 for spec in specs.values():
  for span in spec['recipe']['spans']:
   key=span['iso_offset']
   if key in sources:continue
   at=sum(len(b) for b in sources.values());b=pool[at:at+span['source_bytes']]
   if sha(b)!=span['source_sha256']:raise ValueError('Spans file does not hold the source at ISO offset %d'%key)
   sources[key]=b
 stub_elf=(work/'sdk/packer-source/ps2-packer/stub/unpacking-stub.elf').read_bytes()
 h=struct.unpack_from('<16sHHIIIIIHHHHHH',stub_elf)
 ph=[p for p in(struct.unpack_from('<8I',stub_elf,h[5]+i*h[9])for i in range(h[10]))if p[0]==1 and p[4]][0]
 stub=stub_elf[ph[1]:ph[1]+ph[4]]
 for target,spec in specs.items():
  template=(work/'sdk/ee'/(target+'-template.elf')).read_bytes();_,load=load_segments(template)
  symbols={}
  for line in(work/'sdk/ee'/(target+'-symbols.txt')).read_text().splitlines():
   f=line.split()
   if len(f)==4:symbols.setdefault(int(f[1],16),[]).append(int(f[0],16))
  old=spec['recipe']['spans'];moved=[]
  # each span is the zeroed array of its size; same-size arrays keep their order
  for size in sorted({s['bytes'] for s in old}):
   places=sorted(a-load[2]+load[1] for a in symbols.get(size,[]))
   rows=[s for s in old if s['bytes']==size]
   if len(places)!=len(rows):raise ValueError('%s: %d arrays of %d bytes for %d spans'%(target,len(places),size,len(rows)))
   for s,at in zip(sorted(rows,key=lambda s:s['at']),places):moved.append(dict(s,at=at))
  recipe=dict(spec['recipe'],spans=sorted(moved,key=lambda s:s['at']),template_sha256=sha(template),unpacked_sha256='')
  raw=fill_unchecked(template,recipe,sources)
  recipe['unpacked_sha256']=sha(raw);fill(template,recipe,lambda at,n:sources[at][:n])
  out=raw
  if spec['packing']:
   out=pack(raw,stub,spec['packing'])
   _,lp=load_segments(raw);memory=dict(spec['memory'],bytes=lp[5],entry=struct.unpack_from('<I',raw,24)[0],sha256=sha(raw[lp[1]:lp[1]+lp[4]]+bytes(lp[5]-lp[4])))
   verify_packed(out,memory,spec['packing']);spec['memory']=memory
  spec.update(template=dict(bytes=len(template),sha256=sha(template)),output=dict(bytes=len(out),sha256=sha(out)),recipe=recipe)
  print(target,spec['template'],spec['output'],[s['at'] for s in recipe['spans']])
 (HERE/'launcher-resources.json').write_text(json.dumps(specs,indent=2)+'\n')

def fill_unchecked(template,recipe,sources):
 """fill's checks of every span, without the whole-launcher hash still to be computed"""
 try:fill(template,recipe,lambda at,n:sources[at][:n])
 except ValueError as e:
  if str(e)!='Reconstructed launcher hash mismatch':raise
 out=bytearray(template)
 from native_sprite import sprite
 for s in recipe['spans']:
  src=sources[s['iso_offset']][:s['source_bytes']]
  if s['transform']=='copy':image=src
  else:w,hh,px=sprite(src,s['sprite']);image=struct.pack('<%dI'%len(px),*px)
  out[s['at']:s['at']+s['bytes']]=image
 return bytes(out)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('work',type=Path);p.add_argument('spans',type=Path);a=p.parse_args();requalify(a.work,a.spans)
