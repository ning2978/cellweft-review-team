"""下载可公开获取的论文 PDF，保存为待核候选。Python 3.9+，仅用标准库。

fetch(doi, outdir) 先查 Europe PMC，再查 OpenAlex。可用 url 指定已确认
可公开下载的 HTTPS 期刊链接。补件须传 kind='supp' 与独立 URL。
不读取浏览器、账号、密钥和登录 Cookie。请先检查本地命中，再串行补缺。
"""
import argparse
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import tempfile
import threading
import time
from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit


PDF_LIMIT = 64 * 1024 * 1024
JSON_LIMIT = 3 * 1024 * 1024
TIMEOUT = 15
_lock = threading.Lock()
_next = 0.0
_cooldowns = {}
_errors = (OSError, http.client.HTTPException, ValueError, TypeError,
           AttributeError, RecursionError, OverflowError, RuntimeError)


def _doi(s):
    return re.sub(r'^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)', '',
                  str(s or '').strip(), flags=re.I).lower()


def _url(raw):
    if not isinstance(raw, str) or len(raw) > 4096 or re.search(r'[\x00-\x20\x7f\\]', raw):
        raise ValueError('URL 格式无效')
    p = urlsplit(raw)
    host = p.hostname or ''
    if (p.scheme != 'https' or p.port not in (None, 443) or p.username is not None
            or p.password is not None or '.' not in host or host.endswith('.')
            or host.endswith(('.local', '.internal', '.localhost', '.lan', '.home'))
            or not re.fullmatch(r'[a-z0-9.-]+', host) or p.path.startswith('//')):
        raise ValueError('仅允许无登录信息的公开 HTTPS 域名和 443 端口')
    if any(re.search(r'token|signature|api.?key|password|cookie|authorization|^sig$|^key$',
                     k, re.I) for k, v in parse_qsl(p.query, keep_blank_values=True)):
        raise ValueError('只接受公开链接，请去除凭证或签名')
    return p._replace(fragment='')


def _pace(host):
    global _next
    with _lock:
        now = time.monotonic()
        if now < _cooldowns.get(host, 0):
            raise ValueError('服务限流，稍后再试')
        time.sleep(max(0.0, _next - now))
        _next = time.monotonic() + 1.0


def _public_addresses(host):
    # 仅连接已验证的数值地址。TLS 的域名校验和 SNI 仍使用原始主机名。
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    for family, _, _, _, addr in addresses:
        ip = ipaddress.ip_address(addr[0])
        if (family not in (socket.AF_INET, socket.AF_INET6) or not ip.is_global
                or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local
                or (ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour or ip.teredo
                                        or ip.is_site_local))):
            raise ValueError('拒绝非公网或特殊地址')
    if not addresses:
        raise ValueError('无可用公网地址')
    return sorted(addresses, key=lambda x: x[0] != socket.AF_INET)


def _connection(host):
    addresses = _public_addresses(host)
    context = ssl.create_default_context()
    client = http.client.HTTPSConnection(host, timeout=TIMEOUT, context=context)
    # http.client 直接复用这个已建立、已验证的 TLS 连接，无需二次 DNS。
    for family, socktype, proto, _, addr in addresses[:2]:
        try:
            with socket.socket(family, socktype, proto) as raw:
                raw.settimeout(TIMEOUT)
                raw.connect(addr)
                client.sock = context.wrap_socket(raw, server_hostname=host)
            return client
        except ssl.SSLError:
            raise
        except OSError as exc:
            last_error = exc
    raise last_error


def _get(url, pdf):
    limit = PDF_LIMIT if pdf else JSON_LIMIT
    origin = _url(url).hostname
    for _ in range(4):
        p = _url(url)
        if p.hostname != origin:
            raise ValueError('跨站重定向，需人工确认目标站点')
        _pace(p.hostname)
        client = _connection(p.hostname)
        try:
            path = quote(p.path or '/', safe="/%:@$&,;+=-._~!()*'")
            if p.query:
                path += '?' + quote(p.query, safe="/%:@$&,;+=-._~!()*'?")
            client.request('GET', path, headers={
                'User-Agent': 'CellWeft/5.0 (scholarly OA document check)',
                'Accept': 'application/pdf' if pdf else 'application/json',
                'Accept-Encoding': 'identity', 'Connection': 'close'})
            with client.getresponse() as response:
                if response.status in (301, 302, 303, 307, 308):
                    target = response.getheader('Location')
                    if not target:
                        raise ValueError('跳转缺少目标')
                    url = urljoin(p.geturl(), target)
                    continue
                if response.status in (429, 503):
                    wait = response.getheader('Retry-After', '')
                    seconds = int(wait) if wait.isdigit() and len(wait) < 10 else 3600
                    _cooldowns[p.hostname] = time.monotonic() + max(60, seconds)
                if response.status != 200:
                    raise ValueError('HTTP %s' % response.status)
                if response.getheader('Content-Encoding', 'identity').lower() != 'identity':
                    raise ValueError('不接受压缩响应')
                length = response.getheader('Content-Length')
                if length is not None and not 0 < int(length) <= limit:
                    raise ValueError('文件大小超限或为空')
                body = bytearray()
                deadline = time.monotonic() + 90
                while True:
                    if time.monotonic() > deadline:
                        raise ValueError('响应超时')
                    chunk = response.read1(min(65536, limit + 1 - len(body)))
                    if not chunk:
                        break
                    body.extend(chunk)
                    if len(body) > limit:
                        raise ValueError('接收内容超过上限')
                if length is not None and len(body) != int(length):
                    raise ValueError('实际长度与声明不符')
                return body, p.geturl()
        finally:
            client.close()
    raise ValueError('重定向次数过多')


def _europe(doi):
    query = urlencode({'query': 'DOI:"' + doi + '"', 'resultType': 'core',
                       'format': 'json', 'pageSize': 5})
    raw, _ = _get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + query, False)
    data = json.loads(raw)
    for rec in data['resultList']['result']:
        if _doi(rec.get('doi')) != doi or rec.get('isOpenAccess') != 'Y':
            continue
        for entry in (rec.get('fullTextUrlList') or {}).get('fullTextUrl', []):
            if (entry.get('documentStyle', '').lower() == 'pdf'
                    and (entry.get('availabilityCode') in ('OA', 'F')
                         or entry.get('availability', '').lower() in ('open access', 'free'))
                    and str(entry.get('url')).startswith('https://')):
                yield entry['url']


def _openalex(doi):
    raw, _ = _get('https://api.openalex.org/works/https://doi.org/' +
                  quote(doi, safe='/') + '?select=doi,locations', False)
    data = json.loads(raw)
    if _doi(data.get('doi')) != doi:
        raise ValueError('OpenAlex 返回的 DOI 不一致')
    for version in ('publishedVersion', 'acceptedVersion'):
        for entry in data['locations']:
            if (entry.get('is_oa') is True and entry.get('version') == version
                    and str(entry.get('pdf_url')).startswith('https://')):
                yield entry['pdf_url']


def _store(body, outdir, kind):
    # 只检查基本封装。不能据此判定文章身份、图版或正文完整性。
    if (not re.match(rb'%PDF-[12]\.[0-9]', body) or len(body) > PDF_LIMIT
            or not body[-1024:].rstrip(b' \t\r\n\f\x00').endswith(b'%%EOF')):
        raise ValueError('PDF 文件头或结束标记无效，可能是网页或截断件')
    root = Path(outdir).expanduser().resolve()
    dest = root / kind
    dest.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != dest:
        raise ValueError('目标子目录存在重定向')
    digest = hashlib.sha256(body).hexdigest()
    file = dest / (digest + '.pdf')
    other = root / ('supp' if kind == 'main' else 'main') / file.name
    if other.exists():
        raise ValueError('正文与补件内容相同，需复核文件类别')
    with tempfile.NamedTemporaryFile(dir=dest, delete=False, suffix='.part') as tmp:
        tmp_path = Path(tmp.name)
        try:
            tmp.write(body)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            tmp.close()
            tmp_path.unlink(missing_ok=True)
            raise
    try:
        try:
            # Windows 的 rename 不覆盖已有目标；POSIX 上用新建硬链接防覆盖。
            if os.name == 'nt':
                os.rename(tmp_path, file)
            else:
                os.link(tmp_path, file)
            verb = '已保存'
        except FileExistsError:
            if (file.is_symlink() or file.resolve() != file or not file.is_file()
                    or file.stat().st_size != len(body) or file.read_bytes() != body):
                raise ValueError('已有同名文件与下载内容冲突，未覆盖')
            verb = '已复用'
    finally:
        tmp_path.unlink(missing_ok=True)
    return str(file), digest, verb


def _describe(exc):
    if isinstance(exc, socket.gaierror):
        return f'DNS 解析失败 ({exc.errno})'
    if isinstance(exc, KeyError):
        return '接口字段缺失'
    return type(exc).__name__ + ' ' + str(exc).replace('\n', ' ')[:150]


def fetch(doi, outdir, url=None, kind='main'):
    """返回 status、path、url、note、sha256。仅候选文件有绝对路径。"""
    doi = _doi(doi)
    result = {'status': 'invalid', 'path': '', 'url': '', 'note': '', 'sha256': ''}
    if not re.fullmatch(r'10\.[0-9]{4,9}/[^\s"\\?#\x00-\x1f\x7f]{1,400}', doi):
        return dict(result, note='请核实 DOI')
    if kind not in ('main', 'supp') or (kind == 'supp' and not url):
        return dict(result, note='类型限 main 或 supp，补件需单独提供公开 PDF 链接')
    if url is not None:
        try:
            result['url'] = _url(url).geturl()
        except _errors as exc:
            return dict(result, note=_describe(exc))
        plans = [('指定公开链接', lambda _: [url])]
    else:
        plans = [('Europe PMC', _europe), ('OpenAlex', _openalex)]
    log = []
    failed = False
    seen = set()
    for source, lookup in plans:
        try:
            links = list(dict.fromkeys(lookup(doi)))[:3]
        except _errors + (KeyError,) as exc:
            log.append(source + ' ' + _describe(exc))
            failed = True
            continue
        if not links:
            log.append(source + ' 未列出可用的开放 PDF')
        for link in links:
            if link in seen:
                continue
            seen.add(link)
            try:
                result['url'] = _url(link).geturl()
                body, final = _get(link, True)
                path, digest, verb = _store(body, outdir, kind)
            except _errors as exc:
                failed = True
                log.append(source + ' ' + _describe(exc))
                continue
            log.append(source + ' ' + verb + '候选 PDF，需核首页、版本、正文及补件归属')
            return dict(result, status='candidate', path=path, url=final,
                        note=' / '.join(log), sha256=digest)
    return dict(result, status='failed' if failed else 'unavailable', note=' / '.join(log))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('doi')
    parser.add_argument('outdir')
    parser.add_argument('--url')
    parser.add_argument('--kind', choices=['main', 'supp'], default='main')
    args = parser.parse_args()
    answer = fetch(args.doi, args.outdir, args.url, args.kind)
    print(json.dumps(answer, ensure_ascii=False))
    raise SystemExit(0 if answer['status'] == 'candidate' else 1)
