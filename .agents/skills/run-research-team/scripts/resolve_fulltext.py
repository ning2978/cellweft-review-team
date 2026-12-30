"""Search public full text by DOI/PMID. Network failures are not OA verdicts.
Python 3.10+ standard library. Run from a project work folder, not the skill folder.
"""
import argparse, datetime, hashlib, ipaddress, json, re, socket, time
from pathlib import Path
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from xml.etree import ElementTree as ET

def check_url(url):
    p = urlsplit(url)
    if p.scheme != 'https' or not p.hostname or p.username or p.password or p.port not in (None,443):
        raise ValueError("Requires a public HTTPS URL")
    ips = [x[4][0] for x in socket.getaddrinfo(p.hostname,443, type=socket.SOCK_STREAM)]
    if not ips or not all(ipaddress.ip_address(i).is_global for i in ips):
        raise ValueError("Non-public address")

class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(url, limit=5_000_000):
    check_url(url)
    req = Request(url, headers={'User-Agent':'CellWeft-Fulltext/1.0 (academic literature review)'})
    with build_opener(PublicRedirect()).open(req,timeout=12) as resp:
        data=resp.read(limit+1)
    if len(data)>limit:
        raise ValueError("File exceeds limit")
    return data

def normdoi(x):
    return re.sub(r'^(?:https?://(?:dx\.)?doi.org/|doi:\s*)','',str(x or '').strip().lower())

def validate(r):
    r=dict(r)
    r["doi"]=normdoi(r.get("doi"))
    r["pmid"]=str(r.get("pmid") or "").strip()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,59}',r["id"]) or not r['title'].strip():
        raise ValueError("Bad id or title")
    if r['doi'] and not re.fullmatch(r'10\.\d{4,9}/[^\s]+',r['doi']):
        raise ValueError('Bad DOI for '+r['id'])
    if r['pmid'] and not r['pmid'].isdigit():
        raise ValueError('Bad PMID for '+r['id'])
    if not (r['pmid'] or r['doi']):
        raise ValueError('Identifier required for '+r['id'])
    return r

def candidates(r, source, data):
    files=[]; pages=[]; doi=r['doi']; pmid=r['pmid']
    if source=='EuropePMC':
        for ent in data.get('resultList',{}).get('result',[]):
            d=normdoi(ent.get("doi"))
            p=str(ent.get('pmid') or '')
            if (doi and d and doi!=d) or (pmid and p and p!=pmid):
                continue
            if not ((doi and d==doi) or (pmid and pmid==p)):
                continue
            pmc=ent.get("pmcid","")
            if re.fullmatch(r"PMC[0-9]+",pmc or ""):
                pages.append("https://pmc.ncbi.nlm.nih.gov/articles/"+pmc+"/")
                if ent.get('isOpenAccess')=='Y' and ent.get('inEPMC')!='N':
                    files.append(('xml',f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML'))
            for x in (ent.get('fullTextUrlList') or {}).get('fullTextUrl',[]):
                url=x.get('url') or ''
                if x.get('availabilityCode') in ('OA','F') and url.startswith("https://"):
                    pages.append(url)
                    if x.get('documentStyle')=='pdf' and x.get('availabilityCode')=='OA' and 'ncbi.nlm.nih.gov' not in (urlsplit(url).hostname or ''):
                        files.append(('pdf',url))
    else:
        ids=data.get("ids") or {}
        d=normdoi(data.get("doi") or ids.get('doi'))
        p=str(ids.get("pmid") or "").rstrip('/').split('/')[-1]
        if (doi and d!=doi) or (pmid and p and p!=pmid) or (not doi and p!=pmid):
            raise ValueError("Identifier mismatch")
        for x in data.get("locations") or []:
            if not x.get("is_oa"):
                continue
            if x.get("landing_page_url"):
                pages.append(x["landing_page_url"])
            url=x.get("pdf_url") or ""
            host=urlsplit(url).hostname or ""
            if url.startswith("https://") and not host.endswith("ncbi.nlm.nih.gov"):
                files.append(('pdf',url))
    return list(dict.fromkeys(files)),list(dict.fromkeys(pages))

def looks_like_article(ext,raw):
    if ext=='pdf':
        return raw.lstrip().startswith(b'%PDF-') and b'%%EOF' in raw[-3000:]
    if b'<!ENTITY' in raw.upper():
        return False
    root=ET.fromstring(raw)
    body=root.find('.//{*}body')
    return root.tag.split('}')[-1]=='article' and body is not None and len(''.join(body.itertext()).strip())>=1000

def resolve(r, out, get=fetch):
    doi,pmid=r['doi'],r['pmid']
    q='DOI:"'+doi+'"' if doi else 'EXT_ID:'+pmid+' AND SRC:MED'
    oa='doi:'+quote(doi,safe='/') if doi else 'pmid:'+pmid
    endpoints={'EuropePMC':'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(
        {'query':q,'format':'json','resultType':'core'}),
        'OpenAlex':'https://api.openalex.org/works/'+oa+'?select=id,ids,doi,open_access,locations'}
    record=dict(id=r['id'], title=r['title'], doi=doi, pmid=pmid, channels={}, candidates=[],
                checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
    seen=set()
    for service,url in endpoints.items():
        s=record['channels'][service]={'query':url}
        try:
            data=json.loads(get(url))
            files,pages=candidates(r,service,data)
            s.update(status="searched", locations=pages)
            if service=='OpenAlex':
                s["oa_status"]=(data.get("open_access") or {}).get("oa_status")
            else:
                s["hits"]=data.get("hitCount")
        except Exception as e:
            s.update(status='failed', error=str(e)[:200])
            continue
        for ext,u in files:
            if u in seen: continue
            seen.add(u)
            try:
                raw=get(u,60_000_000)
                if not looks_like_article(ext,raw):
                    raise ValueError("Not a PDF or article XML")
                digest=hashlib.sha256(raw).hexdigest()
                path=out/(r['id']+'-'+digest[:16]+'.'+ext)
                if not path.exists(): path.write_bytes(raw)
                record['candidates'].append(dict(path=path.name,url=u,sha256=digest,source=service))
            except Exception as e:
                s.setdefault('file_errors',[]).append(dict(url=u,error=str(e)[:200]))
    record['status']='verify_files' if record['candidates'] else 'check_web'
    return record

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    data=json.loads(args.input.read_text(encoding='utf-8-sig'))
    if isinstance(data,dict):
        data=data['items']
    rows=[validate(x) for x in data if not x.get('received_main_text') and not x.get('submitted')]
    if len(set(x['id'].lower() for x in rows))!=len(rows): raise ValueError("Duplicate paper id")
    args.output.mkdir(parents=True,exist_ok=True)
    cache={}
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    with (args.output/('retrieval-'+stamp+'.jsonl')).open('x',encoding='utf8') as fout:
        for row in rows:
            key=row['doi'] or 'PMID:'+row['pmid']
            if key not in cache:
                cache[key]=resolve(row,args.output)
                time.sleep(.35)
            rec=cache[key]
            if rec['id']!=row['id']:
                rec=dict(rec,id=row['id'],alias_of=rec['id'],title=row['title'])
            print(json.dumps(rec,ensure_ascii=False),file=fout,flush=True)
            print(rec['id'],rec['status'],*(v['status'] for v in rec['channels'].values()))
if __name__=='__main__':
    main()
