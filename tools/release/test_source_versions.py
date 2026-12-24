"""Meaningful metadata migration/install boundaries with a tiny retail fixture."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import megamix as M,source_versions as V

class VersionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.top=Path(self.tmp.name)
  self.patch=patch.object(V,'ROWS',{('id',1):dict(style='red'),('red',1):dict(style='red'),('red',2):dict(style='red')});self.patch.start()
  self.base=self.manifest('id',[(1,'empress')]);self.red=self.manifest('red',[(1,'happy_sky'),(2,'red')])
  self.root=self.top/'MEGAMIX';self.root.mkdir();self.pack=self.top/'pack';self.pack.mkdir()
  self.put(self.root,self.base);self.put(self.pack,self.red)
  M.finalize_base(self.root,self.base);self.save(self.root/'megamix-package.json',self.base)
  for n,b in [('launcher.cfg',b'personal'),('controllers.0',b'binds'),('scores.dat',b'scores')]:(self.root/n).write_bytes(b)
 def tearDown(self):self.patch.stop();self.tmp.cleanup()
 def save(self,p,v):p.write_text(json.dumps(v))
 def manifest(self,src,rows):
  files={};self.data=getattr(self,'data',{})
  def add(n,b):files[n]=dict(bytes=len(b),sha256=M.hash_bytes(b));self.data[src,n]=b
  for sid,st in rows:
   folder='songs/'+st+'/'+src+'_'+str(sid)
   text='name TEST\n'+('id'if src=='id'else src)+' '+str(sid)+'\n'
   if src!='id':
    rec=bytearray(range(256))+bytearray(0x34);rec[0x54]=12 if sid==1 else 11;add(folder+'/record.bin',bytes(rec));text+='record record.bin\n'
    if sid==2:text+='variant happy_sky/red_1 replace\n'
   add(folder+'/song.txt',text.encode());add(folder+'/card.if',b'graphics')
  if src=='id':
   b=bytearray(0x178bf0+2*0x134);b[0x178bf0+0x134+0x54]=16;add(V.EXE,bytes(b))
  songs=[dict(source=src,sid=sid,style=st,dir=src+'_'+str(sid))for sid,st in rows]
  p=dict(schema=1,kind='base'if src=='id'else'append',source=src,target='console'if src=='id'else'append',contract='test',files=files,songs=songs,style_order=['red','happy_sky','empress'],payload_prefixes=[]if src=='id'else['a']+['songs/'+s['style']+'/'+s['dir']for s in songs])
  if src=='id':p.update(asset_map={},asset_map_hash=M.hash_bytes(M.canonical({})))
  p['content_id']=M.content_id(p);M.validate_manifest(p);return p
 def put(self,root,p):
  for n in p['files']:
   f=root/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(self.data[p['source'],n])
  self.save(root/'megamix-package.json',p)
 def check(self):
  self.assertEqual(M.verify(self.root),[])
  for n,b in [('launcher.cfg',b'personal'),('controllers.0',b'binds'),('scores.dat',b'scores')]:self.assertEqual((self.root/n).read_bytes(),b)
 def test_normalization_changes_only_version_and_owned_paths(self):
  p,routes,changed=V.normalize(self.red,lambda n:(self.pack/n).read_bytes())
  self.assertEqual(p['songs'][0]['style'],'red');self.assertEqual(p['songs'][1],self.red['songs'][1])
  old=(self.pack/'songs/happy_sky/red_1/record.bin').read_bytes();new=changed['songs/red/red_1/record.bin'];self.assertEqual([i for i,(a,b)in enumerate(zip(old,new))if a!=b],[0x54])
  self.assertIn(b'variant red/red_1 replace',changed['songs/red/red_2/song.txt'])
  q,_,c=V.normalize(p,lambda n:changed[n]if n in changed else(self.pack/routes[n]).read_bytes());self.assertEqual(p,q);self.assertEqual(c,{})
 def test_new_pack_requires_new_base_policy(self):
  p,routes,changed=V.normalize(self.red,lambda n:(self.pack/n).read_bytes());new=self.top/'new-pack';new.mkdir()
  for n,old in routes.items():
   f=new/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(changed[n]if n in changed else(self.pack/old).read_bytes())
  self.save(new/'megamix-package.json',p)
  with self.assertRaisesRegex(ValueError,'Update the base'):M.install(new,self.root,progress=lambda _:None)
 def test_incomplete_source_and_wrong_policy_refused(self):
  p=copy.deepcopy(self.red);p['songs'].pop();p['content_id']=M.content_id(p)
  with self.assertRaises(ValueError):V.normalize(p,lambda n:(self.pack/n).read_bytes())
  p=copy.deepcopy(self.red);p['song_versions']={'schema':9};p['content_id']=M.content_id(p)
  with self.assertRaisesRegex(ValueError,'version table'):M.validate_manifest(p)
if __name__=='__main__':unittest.main()
