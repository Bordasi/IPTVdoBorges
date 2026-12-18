#!/usr/bin/env python3
"""Adiciona somente canais publicados pelo próprio provedor, com URL distinta."""
import argparse,json,re,unicodedata,collections
from pathlib import Path
LINHA=re.compile(rb'(?m)^#EXTINF:[^\r\n]*')
def attr(l,k):
 m=re.search(rb'\b'+k.encode()+rb'="([^"]*)"',l);return m[1].decode('utf8','replace') if m else ''
def norm(n):return ''.join(c for c in unicodedata.normalize('NFKD',n.casefold()) if c.isalnum() and not unicodedata.combining(c))
def adicionar(raiz):
 p=raiz/'IPTVBorges.m3u';dados=p.read_bytes();items=json.loads((Path(__file__).parent/'novos_canais_autorizados.json').read_text())
 matches=list(LINHA.finditer(dados)); urls=set();names=collections.Counter();positions={};first_movie=None
 for i,m in enumerate(matches):
  g=attr(m[0],'group-title');a=attr(m[0],'tvg-name') or m[0].rsplit(b',',1)[-1].decode('utf8','replace')
  end=matches[i+1].start() if i+1<len(matches) else len(dados)
  for l in dados[m.end():end].splitlines():
   if l.startswith((b'http://',b'https://')):urls.add(l.decode('utf8','replace'))
  if g.startswith('#'):
   names[norm(re.sub(r'\s*\(alternativo(?:\s+\d+)?\)$','',a,flags=re.I))]+=1;positions[g]=m.start()
  elif first_movie is None and g.startswith('$'):first_movie=m.start()
 inserts=collections.defaultdict(list);rel=[]
 for x in items:
  if x['status']!='manifesto e segmento acessiveis':continue
  if x['url'] in urls:continue
  cat='# 📺 '+x['categoria'];name=x['name'];n=norm(name)
  if names[n]:name+=f' (Alternativo {names[n]})'
  names[n]+=1;urls.add(x['url'])
  if any(c in name for c in '"\r\n') or any(c in x['url'] for c in '\r\n'):raise ValueError('dados invalidos')
  id='30A.'+x['id']+'.us'
  logo=x.get('logo') or ''
  line=f'#EXTINF:-1 tvg-id="{id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{cat}",{name} [EN]\r\n{x["url"]}\r\n'.encode()
  pos=positions.get(cat,first_movie)
  if pos is None:raise RuntimeError('nao foi possivel localizar posicao')
  inserts[pos].append(line);rel.append(x)
 for pos,lines in sorted(inserts.items(),reverse=True):dados=dados[:pos]+b''.join(lines)+dados[pos:]
 p.with_suffix('.m3u.tmp').write_bytes(dados);p.with_suffix('.m3u.tmp').replace(p)
 print('Novos canais:',len(rel))
 return rel
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--raiz',type=Path,default=Path('.'));adicionar(a.parse_args().raiz)
