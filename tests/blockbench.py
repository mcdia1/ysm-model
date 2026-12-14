"""Optional offline BB codec round-trip. Supply a local copy of Blockbench Web."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys,base64,shutil,math,io
from PIL import Image
import os
proj=Path(__file__).resolve().parents[1]
os.chdir(proj)
root=Path(sys.argv[1]).resolve()
def match(a,b,k='root'):
 if type(a)==dict:
  assert a.keys()==b.keys(),(k,a.keys()-b.keys(),b.keys()-a.keys())
  for name,v in a.items():match(v,b[name],k+'.'+name)
 elif type(a)==list:
  assert len(a)==len(b),(k,len(a),len(b))
  for i,(u,v) in enumerate(zip(a,b)):match(u,v,k+'['+str(i)+']')
 elif isinstance(a,(int,float)):assert abs(a-b)<1e-6,(k,a,b)
 else:assert a==b,(k,a,b)
def compare(src,out):
 assert src['format_version']==out['format_version']
 for d in (src,out):
  g=d['minecraft:geometry'][0]; g['bones']={b['name']:b for b in g['bones']}
 match(src,out)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
 page=b.new_page(viewport={'width':600,'height':420},service_workers='block')
 page.add_init_script("""let run=window.requestAnimationFrame.bind(window); window.requestAnimationFrame=f=>window.freeze?0:run(f);""")
 page.add_init_script("""window.addEventListener('unhandledrejection',e=>console.log('Web shell rejection: '+String(e.reason?.message||e.reason?.statusText||e.reason))); """)
 page.on("pageerror",lambda e: print("Web shell message:",str(e)[:400]))
 page.on('console',lambda m:print('log',m.text[:150]) if m.type=='log' else None)
 def offline(r):
  u=r.request.url.partition('?')[0]
  if u.startswith('http://localhost:3115/'):
   file=root/(u.split('3115/')[1] or 'index.html')
   if file.suffix=='.bbmodel':return r.fulfill(content_type='application/json',body=(Path('editable')/file.name).read_text())
   if file.is_file():return r.fulfill(path=file)
   if file.suffix=='.css':return r.fulfill(content_type='text/css',body='body{}')
   if file.suffix=='.js':print('missing',file)
  r.abort()
 page.route('**/*',offline)
 page.goto('http://localhost:3115/',wait_until='load',timeout=30000)
 page.wait_for_timeout(1500)
 page.evaluate("()=>window.freeze=true")
 print(page.evaluate('()=>[typeof Blockbench,window.Blockbench?.version, Object.keys(window.Codecs||{}),typeof newProject,typeof Animator]'))
 pack=Path('pack/chihaya_anon_mygo')
 def data(p):return json.loads((pack/p).read_text())
 for kind in ['arm','main']:
  name='chihaya_anon'+('_arm' if kind=='arm' else '')
  src=data('models/'+kind+'.json')
  texture='data:image/png;base64,'+base64.b64encode((pack/'textures/default.png').read_bytes()).decode()
  an=[{'name':a+'.animation.json','path':a+'.animation.json','content':(pack/('animations/'+a+'.animation.json')).read_text()} for a in (['main','arm','extra'] if kind=='main' else ['fp.arm'])]
  report=page.evaluate("""async ([model,texture,an,name])=>{
   newProject(Formats.bedrock);
   Codecs.bedrock.parse(model,name+'.geo.json');
   Project.name=name;
   let tx=new Texture({name:'default.png'}).fromDataURL(texture).add(false);
   await tx.img.decode();
   for(let file of an)Animator.loadFile(file);
   for(let a of Animation.all) a.path='';
   return [Project.name,Group.all.length,Cube.all.length,Texture.all.length,tx.width,Animation.all.length,Animation.all[1]?.name];
  }""",[src,texture,an,name])
  print(report,flush=True)
  bb=page.evaluate("()=>Codecs.project.compile({compressed:false,absolute_paths:false})")
  mod=json.loads(bb)
  print('saved',mod.keys(),len(bb),mod['meta'],mod['textures'][0].get('source','')[:25],flush=True)
  (Path('editable')/(name+'.bbmodel')).write_text(bb)
  result=page.evaluate("""async name=>{
     let bb=await (await fetch('/'+name+'.bbmodel')).json();
     console.log('Read project file');
     newProject(Formats.bedrock);
     console.log('Empty project');
     Codecs.project.parse(bb,name+'.bbmodel');
     console.log('After project import');
     await Texture.all[0].img.decode();
     window.exported=JSON.stringify(Codecs.bedrock.compile({raw:true}));
     console.log('After geometry export');
     return [Group.all.length,Cube.all.length,Texture.all.length,Animation.all.length,Texture.all[0].width];
  }""",name)
  print('reopened',result,flush=True)
  assert result==[report[1],report[2],report[3],report[5],report[4]]
  geo=page.evaluate('()=>window.exported')
  (proj/'tests'/('roundtrip_'+kind+'.json')).write_text(geo)
  compare(src,json.loads(geo))
  with Image.open(io.BytesIO(base64.b64decode(mod['textures'][0]['source'].split(',')[1]))) as emb:
   assert emb.convert('RGBA').tobytes()==Image.open(pack/'textures/default.png').tobytes()
  print('PASS',kind,'hierarchy, pivots, transforms, all faces and UV rectangles, embedded PNG')
 b.close()
