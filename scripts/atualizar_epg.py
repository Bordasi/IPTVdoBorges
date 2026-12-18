#!/usr/bin/env python3
"""Atualiza o XMLTV a partir de fontes públicas, sem inventar programação."""
import argparse, collections, copy, csv, datetime as dt, gzip, io, json, re, subprocess, unicodedata, xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

FONTES = {
    '0': 'https://raw.githubusercontent.com/matthuisman/i.mjh.nz/master/PlutoTV/br.xml.gz',
    '3': 'https://raw.githubusercontent.com/limaalef/BrazilTVEPG/main/epg.xml',
    '5': 'https://epgshare01.online/epgshare01/epg_ripper_PT1.xml.gz',
    '6': 'https://epgshare01.online/epgshare01/epg_ripper_BR2.xml.gz',
    '7': 'https://epgshare01.online/epgshare01/epg_ripper_BR1.xml.gz',
    '9': 'https://epgshare01.online/epgshare01/epg_ripper_PLEX1.xml.gz',
    '10': 'https://epgshare01.online/epgshare01/epg_ripper_DISTROTV1.xml.gz',
    '11': 'https://epgshare01.online/epgshare01/epg_ripper_US_SPORTS1.xml.gz',
}
BASE = 'https://raw.githubusercontent.com/Bordasi/IPTVdoBorges/main/'
AGORA = dt.datetime.now(dt.timezone.utc)
LINHA = re.compile(rb'(?m)^#EXTINF:[^\r\n]*')
def atributo(linha,nome):
    m = re.search(rb'\b'+nome.encode()+rb'="([^"]*)"', linha)
    return m[1].decode('utf8','replace') if m else ''
def normal(texto):
    return ''.join(c for c in unicodedata.normalize('NFKD',texto.casefold()) if c.isalnum() and not unicodedata.combining(c))
def nome_norm(txt):
    txt = re.sub(r'\s*\(alternativo(?:\s+\d+)?\)\s*$', '',txt,flags=re.I)
    txt = re.sub(r'\s+(?:HD|SD|FHD|UHD|4K)\s*$', '',txt,flags=re.I)
    return normal(txt)
def base_id(txt):
    return re.sub(r'\.alt\d+$','',txt,flags=re.I).split('@')[0]
def data_xml(value):
    try: return dt.datetime.strptime(value,'%Y%m%d%H%M%S %z').astimezone(dt.timezone.utc)
    except (ValueError, TypeError): return None
def fonte_soul(pasta):
    """Grade oficial pública da Soul TV, somente datas e programas publicados."""
    try:
        if pasta: raw=(pasta/'soul.html').read_bytes()
        else:
            raw=subprocess.run(['curl','-fLsS','--connect-timeout','10','--max-time','30','--max-filesize','10000000','https://www.soultv.com.br/'],capture_output=True,timeout=35,check=True).stdout
        m=re.search(rb'<script[^>]*id="ng-state"[^>]*>(.*?)</script>',raw,re.S)
        if not m:raise ValueError('grade ausente')
        canais=json.loads(m[1]).get('channels',[])
        tv=ET.Element('tv')
        tz=ZoneInfo('America/Sao_Paulo')
        aliases={'seriesclassic':'CANAL SÉRIES CLASSIC','tvmeio':'Rede Meio Norte'}
        for c in canais:
            if c.get('is_premium') or not c.get('schedules') or not c.get('name'):continue
            ident='soul.'+str(c['id'])
            ch=ET.SubElement(tv,'channel',{'id':ident})
            ET.SubElement(ch,'display-name').text=c['name']
            if normal(c['name']) in aliases:ET.SubElement(ch,'display-name').text=aliases[normal(c['name'])]
            for p in c['schedules']:
                try:
                    inicio=dt.datetime.fromisoformat(p['combine'])
                    if inicio.tzinfo is None:inicio=inicio.replace(tzinfo=tz)
                    if inicio.astimezone(tz).date()!=AGORA.astimezone(tz).date():continue
                    fim=dt.datetime.combine(inicio.date(),dt.time.fromisoformat(p['time_end']),tzinfo=inicio.tzinfo)
                    if fim<inicio:fim+=dt.timedelta(days=1)
                    if fim<=inicio or fim-inicio>dt.timedelta(days=1) or not p.get('name'):continue
                    pr=ET.SubElement(tv,'programme',{'channel':ident,'start':inicio.strftime('%Y%m%d%H%M%S %z'),'stop':fim.strftime('%Y%m%d%H%M%S %z')})
                    ET.SubElement(pr,'title',{'lang':'pt'}).text=p['name']
                    if p.get('program_description'):ET.SubElement(pr,'desc',{'lang':'pt'}).text=p['program_description']
                except (KeyError,TypeError,ValueError):continue
        if tv.findall('programme'):return tv
    except Exception as e:print('Fonte Soul TV indisponivel:',type(e).__name__)
    return None

def fontes_xml(pasta):
    for chave,url in FONTES.items():
        try:
            if pasta: raw = (pasta/(chave+'.xml')).read_bytes()
            else:
                # bounded download; no access tokens, headers or streams
                p = subprocess.run(['curl','-fLsS','--connect-timeout','10','--max-time','60','--max-filesize','35000000',url],capture_output=True,timeout=65,check=True)
                raw = p.stdout
            if raw[:2]==b'\x1f\x8b':
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: raw=f.read(110_000_001)
            if len(raw)>110_000_000 or b'<!ENTITY' in raw.upper():raise ValueError('XML fora do limite')
            raiz=ET.fromstring(raw)
            if raiz.tag!='tv':raise ValueError('nao XMLTV')
            yield chave,raiz
        except Exception as e:print('Fonte',chave,'indisponivel:',type(e).__name__)
    soul=fonte_soul(pasta)
    if soul is not None:yield 'soul',soul
def carregar(pasta):
    fontes={}
    for chave,root in fontes_xml(pasta):
        canais={c.get('id'):c for c in root.findall('channel') if c.get('id')}
        programas=collections.defaultdict(list)
        for p in root.findall('programme'):
            start,stop=data_xml(p.get('start')),data_xml(p.get('stop'))
            if start and stop and stop>AGORA-dt.timedelta(hours=3) and start<AGORA+dt.timedelta(days=7) and stop>start and p.findtext('title'):
                programas[p.get('channel')].append((start,stop,p))
        idx=collections.defaultdict(set)
        for id,c in canais.items():
            if not programas[id]:continue
            idx[normal(id)].add(id)
            for n in c.findall('display-name'):
                if n.text:idx[nome_norm(n.text)].add(id)
        fontes[chave]=(canais,programas,idx)
        print('Fonte',chave,len(canais),'canais,',sum(map(len,programas.values())),'programas na janela')
    return fontes
def rank_programas(programas):
    atual=any(a<=AGORA<b for a,b,_ in programas)
    futuro=max((b for _,b,_ in programas),default=AGORA)
    return (atual,futuro,len(programas))
def escolher(fontes,ident,nome,url):
    aliases={'spacebrasil':('6','SPACE.br'),'discoverytheater':('6','Discovery.HD.Theater.br'),'hbomundi':('7','São.Paulo/SP..HBO.MUNDI.HD.br'),'hbopop':('7','São.Paulo/SP..HBO.POP.HD.br'),'hboxtreme':('7','São.Paulo/SP..HBO.Xtreme.HD.br')}
    if nome_norm(nome) in aliases:
        k,v=aliases[nome_norm(nome)]
        if k in fontes and fontes[k][1].get(v):return k,v,'alias de emissora brasileira'
    pluto=re.search(r'plu-([a-f0-9]{24})',url,re.I)
    if pluto and '0' in fontes and fontes['0'][1].get(pluto[1]):return '0',pluto[1],'ID Pluto na URL'
    if re.fullmatch(r'[a-f0-9]{24}',ident,re.I) and '0' in fontes and fontes['0'][1].get(ident):return '0',ident,'ID Pluto'
    op=[]
    for chave,(canais,progs,idx) in fontes.items():
        if chave=='0':continue
        if chave=='5' and not (re.search(r'\.pt(?:$|[.@])',ident,re.I) or 'portugal' in nome.lower()):continue
        if chave in ('9','10','11') and not (re.search(r'\.(us|ca|gb|uk|au)(?:$|[.@])',ident,re.I) or 'plex' in url.lower() or 'distro' in url.lower()):continue
        ident_base=base_id(ident)
        for score,busca in [(4,ident_base),(3,normal(ident_base)),(2,nome_norm(nome))]:
            if not busca:continue
            ids={busca} if score==4 and progs.get(busca) else idx.get(busca,set()) if score<4 else set()
            if len(ids)!=1:continue
            id=next(iter(ids))
            # names alone may collide with different national affiliates; exact unique only within source
            if not progs.get(id):continue
            op.append((score,rank_programas(progs[id]),chave,id,'ID exato' if score>=3 else 'nome exato'))
            break
    if not op:return None
    # Prefer a source carrying current programming. Do not replace an exact ID by a different name.
    score=max(x[0] for x in op); op=[x for x in op if x[0]==score]
    _,_,key,id,why=max(op)
    return key,id,why
def atualizar(raiz,pasta=None,ajustar_playlist=False):
    arquivo=raiz/'IPTVBorges.m3u'; original=arquivo.read_bytes()
    fontes=carregar(pasta)
    if not fontes:raise RuntimeError('Nenhuma fonte XMLTV valida; guia anterior preservado')
    mapa={}; rel=[]; mudancas={}; por_id={}
    allmatches=list(LINHA.finditer(original))
    for i,m in enumerate(allmatches):
        linha=m[0];grupo=atributo(linha,'group-title')
        if not grupo.startswith('#') or grupo=='# 📺 Cinema':continue
        nome=atributo(linha,'tvg-name') or linha.rsplit(b',',1)[-1].decode('utf8','replace')
        ident=atributo(linha,'tvg-id')
        prox=allmatches[i+1].start() if i+1<len(allmatches) else len(original)
        linhas=original[m.end():prox].splitlines()
        url=next((x.decode('utf8','replace') for x in linhas if x.startswith((b'https://',b'http://'))),'')
        match=escolher(fontes,ident,nome,url)
        if match:
            key,id,why=match
            if not ident:
                # Only initial repair may add blank identifiers; daily job never changes playlist.
                if ajustar_playlist:
                    ident='borges.'+key+'.'+normal(id)
                    if not ident or ident=='borges.'+key+'.':raise ValueError('ID vazio')
                    q=re.compile(rb'\btvg-id="[^"]*"')
                    new=q.sub(b'tvg-id="'+ident.encode()+b'"',linha,count=1) if q.search(linha) else re.sub(rb'^#EXTINF:[^ ]+ ',lambda x:x[0]+b'tvg-id="'+ident.encode()+b'" ',linha,count=1)
                    mudancas[m.start()]=new
                else:match=None
            if match and ident:
                alvo=(key,id)
                if ident in por_id and por_id[ident]!=alvo:
                    # Ambiguous shared identifier: neither one is claimed matched.
                    por_id[ident]=None;rel.append([nome,grupo,ident,'conflito de ID','','','']);continue
                if ident not in por_id:por_id[ident]=alvo
                rel.append([nome,grupo,ident,'associado',key,id,why]);continue
        rel.append([nome,grupo,ident,'sem grade confirmada','','',''])
    for row in rel:
        if row[3]=='associado' and por_id.get(row[2]) is None:row[3]='conflito de ID'
    tv=ET.Element('tv',{'generator-info-name':'IPTVdoBorges - XMLTV consolidado'})
    total=0; atual=0
    for destino,origem in sorted(por_id.items()):
        if not origem:continue
        key,id=origem;canais,progs,_=fontes[key]
        ch=copy.deepcopy(canais[id]);ch.set('id',destino);tv.append(ch)
    for destino,origem in sorted(por_id.items()):
        if not origem:continue
        key,id=origem;progs=fontes[key][1][id]
        seen=set()
        if any(a<=AGORA<b for a,b,_ in progs):atual+=1
        for a,b,p in sorted(progs,key=lambda x:(x[0],x[1])):
            k=(a,b,p.findtext('title'))
            if k in seen:continue
            seen.add(k);item=copy.deepcopy(p);item.set('channel',destino);tv.append(item);total+=1
    if total<10:raise RuntimeError('Guia sem cobertura suficiente; arquivo anterior preservado')
    if ajustar_playlist:
        nova=LINHA.sub(lambda m:mudancas.get(m.start(),m[0]),original)
        h,resto=nova.split(b'\n',1);nl=b'\r\n' if h.endswith(b'\r') else b'\n'
        h=h.rstrip(b'\r')
        h=re.sub(rb'\s+(?:x-tvg-url|url-tvg|tvg-url)="[^"]*"',b'',h.decode('utf8').encode('utf8'))
        uri=(BASE+'epg.xml').encode()
        nova=h+b' url-tvg="'+uri+b'" x-tvg-url="'+uri+b'"'+nl+resto
        arquivo.with_suffix('.m3u.tmp').write_bytes(nova);arquivo.with_suffix('.m3u.tmp').replace(arquivo)
    epg=raiz/'epg.xml';tmp=epg.with_suffix('.xml.tmp')
    ET.ElementTree(tv).write(tmp,encoding='utf-8',xml_declaration=True)
    assert len(ET.parse(tmp).getroot().findall('programme'))==total
    tmp.replace(epg)
    with (raiz/'RELATORIO-EPG.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['Canal','Grupo','ID playlist','Situacao','Fonte','ID fonte','Criterio']);w.writerows(rel)
    result=collections.Counter(x[3] for x in rel)
    print('RESULTADO',dict(result),'IDs',sum(v is not None for v in por_id.values()),'IDs com programa no momento',atual,'programas',total)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--raiz',type=Path,default=Path('.'));p.add_argument('--fontes-locais',type=Path);p.add_argument('--ajustar-playlist',action='store_true');a=p.parse_args();atualizar(a.raiz,a.fontes_locais,a.ajustar_playlist)
