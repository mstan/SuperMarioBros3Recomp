"""Piranha final stem attributes and the authored W1-1 Goomba pair.

TCP screenshots and first-visible-frame observations cover the owner repros.
Requires Pillow. The traversal floats Mario to preserve the normal enemies.
"""
import argparse,json,pathlib
from PIL import Image
from session import Session,prepare
from validate import REPO,TARGET

def actors(g):
 r=g.ram(0,2048)
 return [dict(slot=i,record=r[0x659+i],id=r[0x671+i],state=r[0x661+i],
              x=r[0x91+i]+256*r[0x76+i]) for i in range(5) if r[0x661+i]]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=pathlib.Path,required=True)
 p.add_argument('--exe',type=pathlib.Path,default=REPO/'build-wide/Release'/TARGET)
 p.add_argument('--out',type=pathlib.Path,default=REPO/'wide-evidence/actor-regression')
 a=p.parse_args();a.rom=a.rom.resolve();a.exe=a.exe.resolve();a.out.mkdir(parents=True,exist_ok=True)
 base=prepare(a.exe,a.rom,pathlib.Path(__file__).with_name('route.txt'),1000,a.out)
 results=[]
 for mode in ('16:9','21:9','32:9','fit'):
  with Session(a.exe,a.rom,a.out,mode) as g:
   if mode=='fit':g.cmd('window_size',w=1720,h=720)
   g.load(base);first={};plant_checked=False
   for k in range(200):
    g.poke(0x553,255);g.poke(0xa2,0x38);g.poke(0x87,1);g.step(3,65)
    s=g.state();o=g.cmd('ws_oam');current=actors(g)
    for actor in current:
     n=actor['record']
     if n not in (4,5) or n in first:continue
     body=[v for v in o['packets'] if abs(v[0]-actor['x'])<=2 and v[2] in (217,219)]
     if not body:continue
     delta=body[0][0]-o['camera']
     # Observe the first complete body tile; the outermost single pixel can
     # still be transparent in this animation frame.
     if delta>s['width']-(s['width']-256)//2-8:continue
     assert delta>=256,(mode,'late Goomba visibility',n,delta,s,current)
     name=f'goomba-{n}-{mode.replace(":","-")}'
     picture=Image.open(g.shot(name)).convert('RGB');x0=(picture.width-256)//2
     # Actual drawn pixels must exist in the wing, rather than only a packet.
     x=x0+delta;y=body[0][1]
     assert len({picture.getpixel((x+c,y+r)) for r in range(16) for c in range(8)})>=3,(name,x,y)
     first[n]=dict(delta=delta,camera=o['camera'],width=s['width'])
    # At this scroll position the first plant is wholly in the left margin.
    stem=[v for v in o['packets'] if v[0] in (360,368) and v[2] in (113,227)]
    if not plant_checked and o['camera']>390 and len(stem)==2:
     left,right=sorted(stem)
     assert left[2]==right[2] and left[3]==2 and right[3]==66,(mode,'stem attributes',stem)
     picture=Image.open(g.shot('plant-'+mode.replace(':','-'))).convert('RGB')
     x0=(picture.width-256)//2;x=x0+left[0]-o['camera'];y=left[1]
     if x>=0:
      # The foliage occupies identical patterns, with the right half mirrored.
      for r in range(min(8,192-y)):
       for c in range(8):assert picture.getpixel((x+c,y+r))==picture.getpixel((x+15-c,y+r)),(mode,x,y,c,r)
     plant_checked=True
    if len(first)==2 and plant_checked:break
   assert len(first)==2 and plant_checked,(mode,first,plant_checked)
   results.append(dict(test='first_visible_goomba_pair',mode=mode,records=first))
   results.append(dict(test='piranha_stem',mode=mode,mirrored=True,palette=2))
   # The real pair can be pending in native bounds after capacity pressure or
   # a camera jump. Both must be retried even after the native scan passed them.
   g.load(base)
   for i in range(8):g.poke(0x661+i,0)
   for i in range(48):g.poke(0x7b10+i,0 if i in (4,5) else 128)
   for addr,v in ((0xfd,0xbc),(0x12,2),(0x90,0x3c),(0x75,3),(0x553,255),(0xa2,0x38),(0x87,1)):g.poke(addr,v)
   g.step(3);pair=[v for v in actors(g) if v['record'] in (4,5)]
   assert {v['record'] for v in pair}=={4,5},(mode,'pending native pair',pair)
   g.shot('pending-pair-'+mode.replace(':','-'))
   results.append(dict(test='retry_pending_native_pair',mode=mode,actors=pair))
   saved=a.out/(mode.replace(':','-')+'.cycstate');g.cmd('save_state',path=str(saved));before=g.shot('saved').read_bytes()
   g.step(5);g.load(saved);assert g.shot('loaded').read_bytes()==before
   g.step(3);assert {v['record'] for v in actors(g) if v['record'] in (4,5)}=={4,5}
   s=g.state();assert s['failures']==0 and s['overflow']==0,s
   results.append(dict(test='actor_save_roundtrip',mode=mode,picture_equal=True))
   # Cross each original spawn column after removing the already activated
   # pair. The native scan used to ignore the wide lifetime and respawn them.
   for actor in pair:g.poke(0x661+actor['slot'],0)
   for i in (4,5):g.poke(0x7b10+i,0)
   for camera in (560,608):
    for addr,v in ((0xfd,camera),(0x12,camera>>8),(0x90,camera+128),(0x75,(camera+128)>>8)):g.poke(addr,v&255)
    g.step(3,65)
    assert not [v for v in actors(g) if v['record'] in (4,5)],(mode,'native edge respawn',camera,actors(g))
   g.shot('no-native-respawn-'+mode.replace(':','-'))
   assert list(g.ram(0x7b14,2))==[0,0],'temporary native spawn masks leaked'
   s=g.state();assert s['native_respawns_blocked']>0 and s['native_mask_returns']>0 and s['native_mask_fallbacks']==0,s
   results.append(dict(test='no_respawn_at_native_columns',mode=mode,guest_flags_restored=True))
 (a.out/'summary.json').write_text(json.dumps(results,indent=2));print(f'{len(results)} actor regression checks passed')

if __name__=='__main__':main()
