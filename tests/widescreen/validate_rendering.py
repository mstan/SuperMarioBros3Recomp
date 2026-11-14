"""Real pellet wrapping, enemy wrapping, HUD anchoring and SMB3 border colors.

Requires Pillow; emits exact repro pictures and save states in wide-evidence.
"""
import argparse,json,pathlib,time
from PIL import Image
from validate import REPO,TARGET
from session import Session,prepare

def rgb(argb):return (argb>>16&255,argb>>8&255,argb&255)

def playfield_origin(g,picture):
 center=(picture.width-256)//2
 if TARGET.startswith('Mega'):return center
 # Map decoder comparisons use the captured PPU scroll phase. Its native
 # picture shifts at level bounds; the separately composed HUD stays centered.
 s=g.state();camera=g.cmd('ws_pixel',x=0,y=80)['wx']
 end=min(s['pages']+1,16)*256
 left=max(0,min(camera-center,max(0,end-picture.width)))
 return camera-left

def background_equal(g,picture,x,y,w,h):
 colors=g.cmd('ws_background',x=x,y=y,w=w,h=h)['argb'];x0=playfield_origin(g,picture)
 for r in range(h):
  for c in range(w):
   actual=picture.getpixel((x0+x+c,y+r));expected=rgb(colors[r*w+c])
   assert actual==expected,dict(x=x+c,y=y+r,actual=actual,expected=expected)

def check_wrap(g,name):
 path=g.shot(name);picture=Image.open(path).convert('RGB');s=g.state()
 oam=g.cmd('ws_oam')['oam'];wrapped=[o for o in oam if o[0]<239 and o[4]==1 and o[5]-s['camera']!=o[3]]
 assert wrapped,(name,s)
 for y,tile,attr,x,kind,world in wrapped:
  if x<248 and y<230:background_equal(g,picture,x,y+1,8,8)
 return dict(test=name,wrapped_tiles=len(wrapped),ghost_pixels_equal_background=True)

def check_borders(g,picture):
 x0=playfield_origin(g,picture);data=g.cmd('ws_oam');rectangles=[]
 for y,tile,attr,x,kind,world in data['oam']:
  if y<192:rectangles.append((x,y+1,8,16))
 for world,y,tile,attr in data['packets']:rectangles.append((world-data['camera'],y,8,16))
 checked=0
 for x in (0,240):
  for y,h in ((0,128),(128,64)):
   colors=g.cmd('ws_background',x=x,y=y,w=16,h=h)['argb']
   for r in range(h):
    for c in range(16):
     px=x+c;py=y+r
     if any(sx<=px<sx+w and sy<=py<sy+height for sx,sy,w,height in rectangles):continue
     actual=picture.getpixel((x0+px,py));expected=rgb(colors[r*16+c])
     assert actual==expected,dict(x=px,y=py,actual=actual,expected=expected)
     checked+=1
 assert checked>3500,checked
 return checked

def check_smb3_bounds(g,state,out):
 """Actual left-edge scene plus explicit presentation-only boundary fixtures."""
 results=[]
 def picture(name):return Image.open(g.shot(name)).convert('RGB')
 def ram():return g.ram(0,2048)+g.ram(0x6000,4096)+g.ram(0x7000,4096)
 def geometry(mode,w=1280):
  g.cmd('video',mode=mode);g.cmd('window_size',w=w,h=720)
  # SDL applies drawable geometry on its event loop while the game is paused.
  time.sleep(.05)
 def hud(p,n):
  x0=(p.width-256)//2
  assert p.crop((x0+8,192,x0+256,240)).tobytes()==n.crop((8,192,256,240)).tobytes(),'HUD moved or changed'
  assert all(p.getpixel((x,y))==(0,0,0) for y in range(192,240) for x in range(p.width) if not x0+8<=x<x0+256),'HUD backdrop is not uniformly black'
 g.load(state);assert g.state()['camera']==0,'boundary fixture must start at native camera0'
 before=ram();g.cmd('save_state',path=str(out/'bounds-before.state'))
 geometry('stock');native=picture('bounds-native')
 assert native.size==(256,240)
 for w in (1280,1720,2560,640):
  geometry('fit',w);p=picture('bounds-left-'+str(w))
  if p.width==256:
   assert p.tobytes()==native.tobytes(),'native-width bypass changed'
   results.append(dict(test='fit_native_width_bypass',window_w=w,width=p.width));continue
  hud(p,native)
  assert p.crop((16,0,240,192)).tobytes()==native.crop((16,0,240,192)).tobytes(),'left boundary crops or misanchors the native view'
  # The existing wide renderer repairs the PPU's native guard columns. Check
  # their actual terrain colors rather than comparing them to masked pixels.
  background_equal(g,p,0,176,16,16)
  results.append(dict(test='left_camera_and_centered_hud',window_w=w,width=p.width,camera=0))
 assert before==ram(),'render/resize changed guest memory'
 g.cmd('save_state',path=str(out/'bounds-after.state'))
 assert (out/'bounds-before.state').read_bytes()==(out/'bounds-after.state').read_bytes(),'render/resize changed current state'
 # No gameplay or traversal claim is made by these coherent camera fixtures.
 # Their captured scroll phase is zero, matching the legal native camera lows.
 for label,page in (('interior',2),('right',g.ram(0x22,1)[0]),('last-page15',15)):
  g.load(state)
  if label=='last-page15':g.poke(0x22,15)
  g.poke(0xfd,0);g.poke(0x12,page)
  geometry('stock');n=picture('bounds-'+label+'-native')
  for w in (1280,2560):
   geometry('fit',w);p=picture('bounds-'+label+'-'+str(w));hud(p,n)
   x0=(p.width-256)//2 if label=='interior' else p.width-256
   assert p.crop((x0+16,0,x0+240,192)).tobytes()==n.crop((16,0,240,192)).tobytes(),(label,'native view cropped or misanchored')
   results.append(dict(test='presentation_boundary_fixture',fixture=label,width=p.width,native_origin=x0,gameplay_coverage=False))
  if label=='last-page15':
   pixel=g.cmd('ws_pixel',x=255,y=16)
   assert pixel['wx']==4095 and pixel['valid']==1,pixel
   g.poke(0x12,16);pixel=g.cmd('ws_pixel',x=0,y=16)
   assert pixel['wx']==4096 and pixel['valid']==0,pixel
   results.append(dict(test='last_page_domain_guard',last_world_x=4095,rejected_world_x=4096,gameplay_coverage=False))
 # This record is genuinely inside the widened left-clamped view at x384,
 # outside the former centered view and the console loader's native lookahead.
 g.load(state);geometry('fit');start=g.state()['spawns']
 for i,value in enumerate((0,0x72,24,0x19,255)):g.poke(0x7b40+i,value)
 for i in range(48):g.poke(0x7b10+i,0)
 for i in range(8):g.poke(0x661+i,0)
 g.poke(0x7b01,0);g.step(4);s=g.state()
 assert s['spawns']==start+1,s
 actors=[i for i in range(5) if g.ram(0x661+i,1)[0] and g.ram(0x659+i,1)[0]==0]
 assert len(actors)==1,actors
 actor=actors[0];x=g.ram(0x91+actor,1)[0]+256*g.ram(0x76+actor,1)[0]
 assert 368<=x<426 and s['camera']==0,(x,s)
 saved=out/'bounds-current.state';g.cmd('save_state',path=str(saved));a=picture('bounds-current')
 packets=[p for p in g.cmd('ws_oam')['packets'] if x-8<=p[0]<x+24 and 0<=p[1]<192]
 assert packets,'visible actor has no captured sprite packet'
 bx=min(p[0] for p in packets);by=min(p[1] for p in packets)
 bw=max(p[0]+8 for p in packets)-bx;bh=min(192,max(p[1]+16 for p in packets))-by
 # Query the established background decoder at the same world rectangle.
 # This camera-only query never advances gameplay and is restored immediately.
 g.poke(0xfd,0);g.poke(0x12,1)
 assert g.cmd('ws_pixel',x=0,y=80)['wx']==256
 colors=g.cmd('ws_background',x=bx-256,y=by,w=bw,h=bh)['argb']
 g.load(saved)
 actor_pixels=sum(a.getpixel((bx+c,by+r))!=rgb(colors[r*bw+c]) for r in range(bh) for c in range(bw))
 assert actor_pixels>0,'captured actor is absent from the presented pixels'
 g.step(8);g.load(saved);b=picture('bounds-restored')
 assert a.tobytes()==b.tobytes(),'current-build picture restore changed'
 results.append(dict(test='visible_projected_actor',world_x=x,camera=0,nonbackground_pixels=actor_pixels,current_restore_exact=True))
 g.load(state);g.poke(0x70a,0);geometry('stock');n=picture('bounds-fallback-native')
 geometry('fit');p=picture('bounds-fallback-wide');x0=(p.width-256)//2
 assert p.crop((x0,0,x0+256,240)).tobytes()==n.tobytes(),'unknown-scene fallback changed'
 results.append(dict(test='unknown_scene_native_fallback',centered=True))
 return results

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=pathlib.Path,required=True)
 p.add_argument('--exe',type=pathlib.Path,default=REPO/'build-wide/Release'/TARGET)
 p.add_argument('--out',type=pathlib.Path,default=REPO/'wide-evidence/rendering-regression')
 p.add_argument('--boundary-state',type=pathlib.Path,help='Prepared current state at the actual SMB3 level start')
 p.add_argument('--bounds-only',action='store_true',help='Run only camera/HUD/visible-actor boundary regressions')
 a=p.parse_args();a.rom=a.rom.resolve();a.exe=a.exe.resolve();a.out.mkdir(parents=True,exist_ok=True)
 if a.bounds_only and not a.boundary_state:p.error('--bounds-only requires --boundary-state')
 mm=TARGET.startswith('Mega');state=a.boundary_state.resolve() if a.boundary_state else prepare(a.exe,a.rom,pathlib.Path(__file__).with_name('route.txt'),1500 if mm else 1000,a.out)
 results=[]
 if not mm and a.boundary_state:
  with Session(a.exe,a.rom,a.out,'fit') as g:results.extend(check_smb3_bounds(g,state,a.out))
 if a.bounds_only:
  (a.out/'summary.json').write_text(json.dumps(results,indent=2));print(f'{len(results)} boundary regression checks passed');return
 for mode in ('16:9','32:9'):
  with Session(a.exe,a.rom,a.out,mode) as g:
   g.load(state)
   if mm:
    for i in range(1,32):g.poke(0x600+i,248)
    g.poke(0x600,80);g.step(4,1);g.step(4,64);g.step(30)
    results.append(check_wrap(g,'pellet-right-'+mode.replace(':','-')))
    picture=Image.open(g.shot('hud-'+mode.replace(':','-'))).convert('RGB');x0=(picture.width-256)//2
    background_equal(g,picture,24,25,8,56)
    assert any(picture.getpixel((8+c,49+r))!=picture.getpixel((0,49+r)) for c in range(8) for r in range(32))
    results.append(dict(test='hud',mode=mode,x=8,original_bar_erased=True))
    saved=a.out/(mode.replace(':','-')+'.cycstate');g.cmd('save_state',path=str(saved));g.shot('saved')
    g.step(5);g.load(saved);g.shot('loaded')
    assert (a.out/'saved.png').read_bytes()==(a.out/'loaded.png').read_bytes()
    # Place a native major enemy in either margin; its wrapped native tiles
    # must be erased as well as rendering the signed actor at the true position.
    for edge,delta in (('right',320),('left',-48)):
     g.load(state);slot=next(i+16 for i,y in enumerate(g.ram(0x610,16)) if y<248)
     for i in range(1,32):
      if i!=slot:g.poke(0x600+i,248)
     for addr,val in ((0x1a,0),(0x1b,1),(0x480,128),(0x460,1),(0x600,68)):g.poke(addr,val)
     x=256+delta
     for addr,val in ((0x480+slot,x),(0x460+slot,x>>8),(0x600+slot,100),(0x6a0+slot,100),(0x440+slot,1)):g.poke(addr,val)
     g.step(3);results.append(check_wrap(g,'enemy-'+edge+'-'+mode.replace(':','-')))
   else:
    # Reproduce the scrolling first-pipe scene; inspect full color in the
    # original guard columns, including pixels omitted by the opacity smoke.
    for k in range(6):
     g.poke(0x553,255);g.step(90,193);g.step(5,65)
     picture=Image.open(g.shot(f'scroll-{mode.replace(":","-")}-{k}')).convert('RGB')
     pixels=check_borders(g,picture)
     s=g.state();assert s['failures']==0 and s['overflow']==0,s
     results.append(dict(test='border_colors',mode=mode,checkpoint=k,camera=s['camera'],background_pixels=pixels))
   s=g.state();assert s['failures']==0 and s['overflow']==0,s
 (a.out/'summary.json').write_text(json.dumps(results,indent=2));print(f'{len(results)} rendering regression checks passed')

if __name__=='__main__':main()
