"""Local review server: observations precede prediction reveal."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json,datetime,os,math
from threading import Lock
ROOT=Path(__file__).resolve().parent
UI_ROOT=ROOT
PORT=8776
LOCK=Lock()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def load(p,default=None):return json.loads(p.read_text()) if p.exists() else default
class Handler(BaseHTTPRequestHandler):
 def reply(self,value,code=200,ctype='application/json'):
  b=value if isinstance(value,bytes) else json.dumps(value,ensure_ascii=False).encode()
  self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  path=self.path.split('?')[0]
  if path=='/':return self.reply((UI_ROOT/'index.html').read_bytes(),ctype='text/html; charset=utf-8')
  if path=='/api/items':
   rows=load(ROOT/'manifest.private.json')
   return self.reply([{k:v for k,v in r.items() if k not in ('path','source_sha256')}|{'annotation':load(ROOT/'annotations'/f"{r['id']}.json")} for r in rows])
  parts=path.strip('/').split('/')
  if len(parts)==2 and parts[0]=='images' and parts[1] in [f"{r['id']}.png" for r in load(ROOT/'manifest.private.json',[])]:return self.reply((ROOT/'images'/parts[1]).read_bytes(),ctype='image/png')
  if len(parts)==3 and parts[:2]==['api','prediction'] and parts[2] in [r['id'] for r in load(ROOT/'manifest.private.json',[])]:
   ident=parts[2];p=ROOT/'annotations'/f'{ident}.json'
   with LOCK:
    a=load(p)
    if not a:return self.reply({'error':'Save an observation before revealing predictions.'},403)
    if not a.get('first_revealed_at'):
     a['first_revealed_at']=now();p.write_text(json.dumps(a,indent=2,ensure_ascii=False))
   return self.reply(load(ROOT/'predictions'/f'{ident}.json'))
  self.reply({'error':'Not found'},404)
 def do_POST(self):
  if self.path!='/api/save':return self.reply({'error':'Not found'},404)
  origin=self.headers.get('Origin')
  if origin and origin not in (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'):return self.reply({'error':'Origin rejected'},403)
  try:
   length=int(self.headers.get('Content-Length','0'))
   if not 0<length<=100000:raise ValueError('Invalid request size')
   a=json.loads(self.rfile.read(length));ident=a['id'];rows=load(ROOT/'manifest.private.json');r=next(x for x in rows if x['id']==ident)
   if a['observation'] not in ['groups','none','unjudgeable','partial']:raise ValueError('Choose observation status')
   groups=a['groups']
   if not isinstance(groups,list) or len(groups)>20:raise ValueError('Too many groups')
   for g in groups:
    if not isinstance(g,list) or len(g)>4:raise ValueError('Each group may contain at most four points')
    for pt in g:
     if len(pt)!=2 or not all(type(v) in (int,float) and math.isfinite(v) for v in pt) or not (0<=pt[0]<r['width'] and 0<=pt[1]<r['height']):raise ValueError('Point outside image')
   if a['observation']=='groups' and (not groups or any(len(g)!=4 for g in groups)):raise ValueError('Complete every group with four points, or choose uncertain/partial')
   with LOCK:
    p=ROOT/'annotations'/f'{ident}.json';old=load(p,{})
    if a.get('revision',0)!=old.get('revision',0):return self.reply({'error':'This image changed in another tab. Refresh before saving.'},409)
    stamp=now();record=dict(id=ident,source_sha256=r['source_sha256'],observation=a['observation'],groups=groups,notes=str(a.get('notes',''))[:4000],prediction_feedback=str(a.get('prediction_feedback',''))[:200],revision=old.get('revision',0)+1,saved_at=stamp,first_revealed_at=old.get('first_revealed_at'),reference_edited_after_reveal=old.get('reference_edited_after_reveal',False) or bool(old.get('first_revealed_at') and (groups!=old.get('groups') or a['observation']!=old.get('observation'))),physical_names_verified=False)
    if old:
     with (ROOT/'annotations'/'history.jsonl').open('a') as f:f.write(json.dumps(old,ensure_ascii=False)+'\n')
    temp=p.with_suffix('.tmp');temp.write_text(json.dumps(record,indent=2,ensure_ascii=False));os.replace(temp,p)
   self.reply(record)
  except (ValueError,TypeError,KeyError,StopIteration) as e:self.reply({'error':str(e) or 'Invalid request'},400)
def serve(state, port=8776):
 global ROOT,PORT
 ROOT=Path(state).resolve();PORT=port
 print(f'Review: http://127.0.0.1:{PORT}/ (local only)',flush=True)
 ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
