"""Complete Paragoomba body/wings before native visibility and at both margins."""
import argparse,json,pathlib
from PIL import Image
from session import Session,prepare
from validate import REPO,TARGET

def find_actor(g):
 r=g.ram(0,2048)
 return next((dict(slot=i,x=r[0x91+i]+256*r[0x76+i]) for i in range(5)
              if r[0x661+i] and r[0x671+i] in (0x73,0x74)),None)

def check_draw(g,name,actor):
 o=g.cmd('ws_oam');picture=Image.open(g.shot(name)).convert('RGB');x0=(picture.width-256)//2
 pieces=[v for v in o['packets'] if actor['x']-4<=v[0]<=actor['x']+14 and
         ((v[2] in (217,219) and v[3]&3==1) or (v[2] in (205,207) and v[3]&3==2))]
 body=[v for v in pieces if v[2] in (217,219)];wings=[v for v in pieces if v[2] in (205,207)]
 assert len(body)==2 and len(wings)==2,(name,actor,o)
 assert sorted(v[3] for v in wings)==[2,66],(name,wings)
 for x,y,tile,attr in pieces:
  sx=x-o['camera']+x0
  assert 0<=sx and sx+8<=picture.width,(name,sx,picture.width)
  colors={picture.getpixel((sx+c,y+r)) for c in range(8) for r in range(16)}
  assert len(colors)>=3,(name,tile,colors)
  if tile in (205,207):assert any(min(c)>=200 for c in colors),(name,'wing pixels absent',colors)
 return dict(test=name,body_tiles=2,wing_tiles=2,delta=body[0][0]-o['camera'])

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=pathlib.Path,required=True)
 p.add_argument('--exe',type=pathlib.Path,default=REPO/'build-wide/Release'/TARGET)
 p.add_argument('--out',type=pathlib.Path,default=REPO/'wide-evidence/paragoomba-regression')
 a=p.parse_args();a.rom=a.rom.resolve();a.exe=a.exe.resolve();a.out.mkdir(parents=True,exist_ok=True)
 base=prepare(a.exe,a.rom,pathlib.Path(__file__).with_name('route.txt'),1000,a.out);results=[]
 for mode in ('16:9','21:9','32:9','fit'):
  with Session(a.exe,a.rom,a.out,mode) as g:
   if mode=='fit':g.cmd('window_size',w=1720,h=720)
   g.load(base);found=None;label=mode.replace(':','-');capacity_fixture=0
   for k in range(230):
    g.poke(0x553,255);g.poke(0xa2,0x38);g.poke(0x87,1);g.step(3,65)
    actor=find_actor(g)
    if not actor:
     # At 32:9 the unchanged five-slot pool can be full before this record
     # enters view. Remove an earlier enemy as a player kill would, so this
     # case isolates drawing with capacity available; it does not prove that
     # pool exhaustion is solved. Fit/16:9/21:9 use the unmodified population.
     if mode=='32:9' and g.state()['camera']>350:
      r=g.ram(0,2048);live=[i for i in range(5) if r[0x661+i]]
      if len(live)==5:
       slot=min(live,key=lambda i:r[0x91+i]+256*r[0x76+i])
       g.poke(0x661+slot,0);g.poke(0x7b10+r[0x659+slot],0);capacity_fixture+=1
     continue
    o=g.cmd('ws_oam');body=[v for v in o['packets'] if abs(v[0]-actor['x'])<=2 and v[2] in (217,219) and v[3]&3==1]
    if not body or actor['x']-o['camera']+18>(g.state()['width']+256)//2:continue
    found=check_draw(g,'early-'+label,actor)
    found['capacity_fixture_removed']=capacity_fixture
    assert found['delta']>=256,(mode,'first complete draw appeared in native bounds',found)
    results.append(found);break
   assert found,(mode,'Paragoomba never appeared in wing')
   state=a.out/(label+'.cycstate');g.cmd('save_state',path=str(state))
   for edge,delta in (('left',-48),('right',300)):
    g.load(state);actor=find_actor(g);slot=actor['slot'];cam=g.state()['camera'];x=cam+delta
    for i in range(5):
     if i!=slot:g.poke(0x661+i,0)
    for addr,v in ((0x91+slot,x),(0x76+slot,x>>8),(0xa3+slot,0x70),(0x88+slot,1),(0x553,255)):g.poke(addr,v&255)
    g.step(2);actor=find_actor(g);assert actor,(mode,edge,'culled inside view')
    results.append(check_draw(g,edge+'-'+label,actor))
   saved=a.out/(label+'-margin.cycstate');g.cmd('save_state',path=str(saved));before=g.shot('saved').read_bytes()
   g.step(5);g.load(saved);assert g.shot('loaded').read_bytes()==before
   results.append(dict(test='save_roundtrip',mode=mode,picture_equal=True))
   actor=find_actor(g);slot=actor['slot'];x=g.state()['camera']+900
   g.poke(0x91+slot,x&255);g.poke(0x76+slot,x>>8);g.step(12)
   assert not find_actor(g),(mode,'outside-view Paragoomba not culled')
   s=g.state();assert s['failures']==0 and s['overflow']==0 and s['native_mask_fallbacks']==0,s
   results.append(dict(test='outside_culling',mode=mode,removed=True))
 (a.out/'summary.json').write_text(json.dumps(results,indent=2));print(f'{len(results)} Paragoomba regression checks passed')

if __name__=='__main__':main()
