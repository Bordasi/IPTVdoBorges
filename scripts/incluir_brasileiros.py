#!/usr/bin/env python3
"""Inclui canais PT-BR verificados; preserva os registros anteriores byte a byte."""
import collections,csv,hashlib,io,json,re,subprocess,unicodedata,urllib.parse
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS=16_000_000
LINHA=re.compile(rb'(?m)^#EXTINF:[^\r\n]*')
ALT=re.compile(r'\s*\(alternativo(?:\s+(\d+))?\)\s*$',re.I)
BASE='https://raw.githubusercontent.com/Bordasi/IPTVdoBorges/main/'
def attr(l,k):
 m=re.search(rb'\b'+k.encode()+rb'="([^"]*)"',l);return m[1].decode('utf8','replace') if m else ''
def norm(n):
 return ''.join(c for c in unicodedata.normalize('NFKD',ALT.sub('',n).casefold()) if c.isalnum() and not unicodedata.combining(c))
def baixar_logo(u,raiz):
 if not u:return '','logo pendente'
 if urllib.parse.urlsplit(u).hostname not in {'www.lineup.tv.br','canalgoat.com.br','www.soultv.com.br'}:raise ValueError('origem de logo nao prevista')
 try:
  p=subprocess.run(['curl','-fLsS','--max-time','15','--max-filesize','3000000','--proto','=https','--proto-redir','=https',u],capture_output=True,timeout=18,check=True)
  im=Image.open(io.BytesIO(p.stdout));im.seek(0);im=im.convert('RGBA')
  if min(im.size)<20 or not im.getbbox():raise ValueError('imagem invalida')
  im.thumbnail((476,476),Image.Resampling.LANCZOS);canvas=Image.new('RGBA',(512,512));canvas.alpha_composite(im,((512-im.width)//2,(512-im.height)//2))
  out=io.BytesIO();canvas.save(out,format='PNG',optimize=True)
  b=out.getvalue();fn=hashlib.sha256(b).hexdigest()[:24]+'.png';(raiz/'logos').mkdir(exist_ok=True);(raiz/'logos'/fn).write_bytes(b)
  return BASE+'logos/'+fn,'logo hospedado'
 except Exception as e:
  print('Logo pendente:',u,type(e).__name__);return u,'logo externo - espelhamento pendente'
def incluir(raiz,catalogo):
 arquivo=raiz/'IPTVBorges.m3u'; dados=arquivo.read_bytes()
 items=json.loads(catalogo.read_text())
 matches=list(LINHA.finditer(dados)); registros={}; nomes=collections.defaultdict(list); posicoes={}; primeiro_filme=None
 for i,m in enumerate(matches):
  grupo=attr(m[0],'group-title'); nome=attr(m[0],'tvg-name') or m[0].rsplit(b',',1)[-1].decode('utf8','replace')
  fim=matches[i+1].start() if i+1<len(matches) else len(dados)
  registro=dados[m.start():fim]
  for l in dados[m.end():fim].splitlines():
   if l.startswith((b'http://',b'https://')):registros[l.decode('utf8','replace')]=(m[0],grupo,nome)
  if grupo.startswith('#'):
   nomes[norm(nome)].append((nome,attr(m[0],'tvg-id'),attr(m[0],'tvg-logo')))
   posicoes[grupo]=fim
  elif primeiro_filme is None and grupo.startswith('$'):primeiro_filme=m.start()
 inserts=collections.defaultdict(list);rel=[];novos=[]
 relpath=raiz/'RELATORIO-CANAIS-BRASILEIROS.csv'
 historico={}
 if relpath.exists():
  with relpath.open(encoding='utf-8-sig',newline='') as f:
   linhas=list(csv.reader(f,delimiter=';'))
   historico={r[3]:r for r in linhas[1:] if len(r)==9}
 for x in items:
  if x.get('idioma')!='PT-BR' or x.get('status')!='manifesto e segmento acessiveis':continue
  url=x['url'];nome=x['name'];g='# 📺 '+x['categoria'];n=norm(nome)
  if url in registros:
   linha,grupo,vnome=registros[url];rel.append(historico.get(url,[vnome,grupo,'ja presente',url,x['fonte'],x.get('verificado_em',''),attr(linha,'tvg-id'),attr(linha,'tvg-logo'),'mantido']));continue
  similares=nomes[n]
  alt=bool(similares); id='borges.br.'+n
  logo='';situacao='novo canal'
  if alt:
   numeros=[int(m[1] or 1) if (m:=ALT.search(z[0])) else 0 for z in similares]
   proximo=max(numeros)+1
   base=next((z for z in similares if not ALT.search(z[0])),similares[0])
   id=re.sub(r'\.alt\d+$','',base[1]) or id
   nome+=f' (Alternativo {proximo})';logo=next((z[2] for z in [base]+similares if z[2]),'')
   situacao='link alternativo'
  if any(c in nome+id+g+url for c in '"\r\n') or not url.startswith('https://'):raise ValueError('registro invalido')
  status_logo='logo existente reutilizado' if logo else 'logo pendente'
  if not logo:logo,status_logo=baixar_logo(x.get('logo',''),raiz)
  pos=posicoes.get(g,primeiro_filme)
  if pos is None:raise RuntimeError('grupo sem ponto de insercao')
  newline=b'\r\n' if b'\r\n' in dados[:1024] else b'\n'
  linhas=[f'#EXTINF:-1 tvg-id="{id}" tvg-name="{nome}" tvg-logo="{logo}" tvg-country="BR" group-title="{g}",{nome}',url]
  registro=newline.join(z.encode() for z in linhas)+newline
  inserts[pos].append(registro);novos.append(registro)
  nomes[n].append((nome,id,logo));registros[url]=(linhas[0].encode(),g,nome)
  rel.append([nome,g,situacao,url,x['fonte'],x.get('verificado_em',''),id,logo,status_logo])
 nova=dados
 for pos,reg in sorted(inserts.items(),reverse=True):nova=nova[:pos]+b''.join(reg)+nova[pos:]
 ver=nova
 for registro in novos:
  assert ver.count(registro)==1
  ver=ver.replace(registro,b'',1)
 assert ver==dados,'registro anterior alterado'
 arquivo.with_suffix('.m3u.tmp').write_bytes(nova);arquivo.with_suffix('.m3u.tmp').replace(arquivo)
 with (raiz/'RELATORIO-CANAIS-BRASILEIROS.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(['Canal','Categoria','Situacao','URL','Fonte oficial ou distribuidora','Verificacao UTC','ID','Logo','Situacao logo']);w.writerows(rel)
 print('Novos registros brasileiros:',len(novos),dict(collections.Counter(r[2] for r in rel)),'total:',len(list(LINHA.finditer(nova))))
 return rel
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--raiz',type=Path,default=Path('.'));args=ap.parse_args()
 incluir(args.raiz,Path(__file__).with_name('canais_brasileiros.json'))
