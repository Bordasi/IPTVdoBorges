#!/usr/bin/env python3
"""Reparacao de logos em diretorio temporario: precisa de atual.m3u, logos-api.json e channels-api.json.
Nao modifica URLs de reproducao. Gera entrega/IPTVBorges.m3u e logos/.
"""
import re,json,collections,hashlib,io,os,concurrent.futures,subprocess,urllib.parse,ipaddress,unicodedata,csv,time
from pathlib import Path
from PIL import Image,ImageOps
Image.MAX_IMAGE_PIXELS=25_000_000
base=Path('entrega'); logos=base/'logos';logos.mkdir(parents=True,exist_ok=True)
cache=Path('cache');cache.mkdir(exist_ok=True)
data=Path('atual.m3u').read_bytes()
pattern=re.compile(rb'(?m)^#EXTINF:[^\r\n]*')
attr=lambda l,k: (m[1].decode('utf-8','replace') if (m:=re.search(rb'\b'+k.encode()+rb'="([^"]*)"',l)) else '')
def norm(t):return ''.join(c for c in unicodedata.normalize('NFKD',t.lower()) if c.isalnum() and not unicodedata.combining(c))
catalog=collections.defaultdict(list)
for x in json.load(open('logos-api.json')):
 if x.get('url'):catalog[x['channel'].lower()].append(x)
names=collections.defaultdict(set)
for x in json.load(open('channels-api.json')):
 if x.get('country')=='BR':
  for n in [x['name']]+(x.get('alt_names') or []):names[norm(n)].add(x['id'].lower())
aliases={'discoverychannel':'discoverychannellatinamerica.us','discoverykids':'discoverykidslatinamerica.us','discoveryscience':'discoverysciencelatinamerica.us','discoverytheater':'discoverytheater.br','discoveryworld':'discoveryworld.us','discoveryturbo':'discoveryturbolatinamerica.us','spacebrasil':'space.ar'}
aliases.update({'ae':'aelatinamerica.us','tvificcao':'tvificcao.pt','tvi':'tvi.pt','tooncastbrasil':'tooncastbrasil.br','arirang':'arirangtv.kr','canalextremadura':'canalextremadura.es','motorvisionbrasil':'motorvision.de'})
def candidates(cid,name):
 cid=re.sub(r'\.alt\d+$','',cid.lower()).split('@')[0]
 ids=[cid] if cid in catalog else []
 nn=norm(re.sub(r'\s*\(alternativo\s+\d+\)$','',name,flags=re.I))
 if nn in aliases:ids.append(aliases[nn])
 ids+=list(names.get(norm(re.sub(r'\s*\(alternativo\s+\d+\)$','',name,flags=re.I)),[])) if len(names.get(norm(re.sub(r'\s*\(alternativo\s+\d+\)$','',name,flags=re.I)),[]))==1 else []
 rows=[]
 for i in dict.fromkeys(ids):
  rows+=sorted(catalog[i],key=lambda x:(x.get('feed') is None, x.get('in_use') is True,x.get('format')=='PNG',min(x.get('width') or 0,1500)),reverse=True)[:5]
 return list(dict.fromkeys(x['url'] for x in rows))
def allowed(u):
 try:
  p=urllib.parse.urlsplit(u)
  if p.scheme not in ('http','https') or not p.hostname or p.username or p.password or '.' not in p.hostname:return False
  if p.hostname.lower().endswith(('.local','.localhost','.internal')):return False
  try:return ipaddress.ip_address(p.hostname).is_global
  except ValueError:return True
 except:return False
def get(u):
 if not allowed(u):return None,'URL invalida'
 key=hashlib.sha256(u.encode()).hexdigest()
 if (cache/(key+'.ok')).exists() and (logos/(cache/(key+'.ok')).read_text()).exists():return (cache/(key+'.ok')).read_text(),'ok'
 if (cache/(key+'.fail')).exists():return None,(cache/(key+'.fail')).read_text()
 path=cache/(key+'.tmp'); result=None; reason='falha'
 for address in dict.fromkeys(([u.replace('http://','https://',1)] if u.startswith('http://') else [])+[u]):
  try:
   p=subprocess.run(['curl','-sS','-L','--max-redirs','4','--connect-timeout','5','--max-time','20','--max-filesize','7000000','--proto','=http,https','--proto-redir','=http,https','-f','-o',str(path),address],capture_output=True,timeout=23)
   if p.returncode: reason='HTTP/rede '+str(p.returncode);continue
   b=path.read_bytes()
   # Generic or non-image content is rejected; SVG not executed or rasterized here.
   im=Image.open(io.BytesIO(b));im.load()
   if im.width<24 or im.height<24:raise ValueError('imagem muito pequena')
   im=im.convert('RGBA'); im.thumbnail((476,476),Image.Resampling.LANCZOS)
   if im.getbbox() is None:raise ValueError('imagem vazia')
   canvas=Image.new('RGBA',(512,512));canvas.alpha_composite(im,((512-im.width)//2,(512-im.height)//2))
   # Palette preserves transparency, makes download smaller.
   out=io.BytesIO();canvas.quantize(colors=256,method=Image.Quantize.FASTOCTREE).save(out,format='PNG',optimize=True)
   png=out.getvalue(); fn=hashlib.sha256(png).hexdigest()[:24]+'.png'; (logos/fn).write_bytes(png)
   result=fn;break
  except Exception as e:reason=type(e).__name__+': '+str(e)[:100]
 if path.exists():path.unlink()
 (cache/(key+('.ok' if result else '.fail'))).write_text(result or reason)
 return result, 'ok' if result else reason
rows=[]
for m in pattern.finditer(data):
 l=m[0]; g=attr(l,'group-title')
 if not g.startswith('#') or g=='# 📺 Cinema':continue
 name=attr(l,'tvg-name') or l.rsplit(b',',1)[-1].decode('utf-8','replace')
 cid=attr(l,'tvg-id'); old=attr(l,'tvg-logo')
 rows.append((m.start(),l,g,name,cid,old,candidates(cid,name)))
urls=list(dict.fromkeys(r[5] for r in rows if allowed(r[5])))
print('initial',len(rows),len(urls),flush=True)
def batch(urls,status):
 res={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=36) as ex:
  futures={ex.submit(get,u):u for u in urls}
  for i,f in enumerate(concurrent.futures.as_completed(futures),1):
   try:res[futures[f]]=f.result()
   except Exception as e:res[futures[f]]=(None,str(e))
   if i%50==0 or i==len(urls):print(status,i,len(urls),'ok',sum(bool(v[0]) for v in res.values()),flush=True)
 return res
res=batch(urls,'originais')
pending=[r for r in rows if not res.get(r[5],(None,))[0]]
print('pendentes',len(pending),flush=True)
fallback=list(dict.fromkeys(u for r in pending for u in r[6] if allowed(u) and u not in res))
res.update(batch(fallback,'catalogo'))
# Reuse known valid images only for identical normalized channel names or IDs with explicit regional identity.
same=collections.defaultdict(set)
def identity(r):return re.sub(r'\.alt\d+$','',r[4].lower()) or 'nome:'+norm(re.sub(r'\s*\(alternativo\s+\d+\)$','',r[3],flags=re.I))
for r in rows:
 if (v:=res.get(r[5],(None,))[0]):same[identity(r)].add(v)
replacements={}; report=[];used=set()
for r in rows:
 pos,l,g,name,cid,old,cs=r
 fn=res.get(old,(None,))[0]; source=old; status='logo original espelhada'
 if not fn:
  for u in cs:
   if (fn:=res.get(u,(None,))[0]):source=u; status='logo de catalogo';break
 if not fn and len(same[identity(r)])==1:
  fn=next(iter(same[identity(r)]));status='logo do mesmo canal';source='registro equivalente'
 if fn:
  used.add(fn)
  new='https://raw.githubusercontent.com/Bordasi/IPTVdoBorges/main/logos/'+fn
  q=re.compile(rb'\btvg-logo="[^"]*"')
  x=q.sub(b'tvg-logo="'+new.encode()+b'"',l,count=1) if q.search(l) else re.sub(rb'^#EXTINF:[^ ]+ ',lambda m:m[0]+b'tvg-logo="'+new.encode()+b'" ',l,count=1)
  assert attr(x,'tvg-logo')==new
  replacements[pos]=x
 else:status='pendente - original preservado';source=''
 report.append((name,g,cid,status,old,source,fn or ''))
new=pattern.sub(lambda m:replacements.get(m.start(),m[0]),data)
# check only logo attrs changed, and all non-channel lines identical
strip=lambda d:pattern.sub(lambda m:re.sub(rb' tvg-logo="[^"]*"',b'',m[0].decode('utf-8','surrogateescape').encode('utf-8','surrogateescape'),count=1) if attr(m[0],'group-title').startswith('#') else m[0],d)
assert strip(new)==strip(data),'conteudo fora dos logos alterado'
(base/'IPTVBorges.m3u').write_bytes(new)
for p in logos.glob('*.png'):
 if p.name not in used:p.unlink()
with (base/'RELATORIO-LOGOS.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Canal','Grupo','ID','Situacao','Logo anterior','Fonte','Arquivo']);w.writerows(report)
print('FINAL',collections.Counter(r[3] for r in report),'logos',len(used),'bytes',sum(p.stat().st_size for p in logos.glob('*.png')),flush=True)
