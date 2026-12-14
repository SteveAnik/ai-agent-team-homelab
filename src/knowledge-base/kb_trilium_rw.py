#!/usr/bin/env python3
"""Trilium ETAPI helper. Creds ~/.config/kb/trilium.env (never print).
  trilium.py list                      # notes under the root note
  trilium.py get <noteId|title>        # content as text
  trilium.py put "<title>" file.md     # create/update by title under the root note (md converted to HTML)
  Markdown: [[Note Title]] makes an internal link (shows in Note Map).
  trilium.py rm <noteId|title>  |  search <query>
Root note id stored in ~/.config/kb/trilium.env as KB_ROOT."""
import sys, os, re, json, html, urllib.request, urllib.parse
E = dict(l.strip().split('=', 1) for l in open(os.path.expanduser('~/.config/kb/trilium.env')) if '=' in l)
U = E['TRILIUM_URL'] + '/etapi'
def call(m, p, body=None, ctype='application/json', raw=False):
    d = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(U + p, d, {'Authorization': E['TRILIUM_TOKEN'], 'Content-Type': ctype}, method=m)
    t = urllib.request.urlopen(r).read().decode()
    return t if raw else (json.loads(t) if t else None)
ROOT = E.get('KB_ROOT')
_ids = {}
def idmap():
    if not _ids:
        def walk(i):
            n = call('GET', '/notes/' + i)
            _ids[n['title']] = n['noteId']
            for c in n['childNoteIds']: walk(c)
        walk(ROOT)
    return _ids
def link(m):
    t = m[1]; i = idmap().get(t)
    return '<a class="reference-link" href="#root/%s/%s">%s</a>' % (ROOT, i, t) if i else t
def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\[\[(.+?)\]\]', link, s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'(https?://[^\s<)]+)', r'<a href="\1">\1</a>', s)
def md2html(md):
    out, lst, code = [], None, False
    def close():
        nonlocal lst
        if lst: out.append('</%s>' % lst); lst = None
    for ln in md.split('\n'):
        if ln.startswith('```'):
            close(); out.append('</code></pre>' if code else '<pre><code>'); code = not code; continue
        if code: out.append(html.escape(ln)); continue
        m = re.match(r'^(#{1,6}) (.*)', ln)
        if m: close(); out.append('<h%d>%s</h%d>' % (len(m[1]) + 1, inline(m[2]), len(m[1]) + 1)); continue
        m = re.match(r'^(\s*)([-*]|\d+\.) (.*)', ln)
        if m:
            t = 'ol' if m[2][0].isdigit() else 'ul'
            if lst != t: close(); out.append('<%s>' % t); lst = t
            out.append('<li>%s</li>' % inline(m[3])); continue
        if ln.strip() == '': close(); continue
        close(); out.append('<p>%s</p>' % inline(ln.strip()))
    close(); return '\n'.join(out)
def kids():
    return [call('GET', '/notes/' + i) for i in call('GET', '/notes/' + ROOT)['childNoteIds']]
def find(x):
    for n in kids():
        if x in (n['noteId'], n['title']): return n
a = sys.argv[1:]
if a[0] == 'list':
    for n in kids(): print(n['noteId'], n['title'])
elif a[0] == 'get':
    n = find(a[1]) or call('GET', '/notes/' + a[1]); t = call('GET', '/notes/%s/content' % n['noteId'], raw=True)
    t = re.sub(r'</(p|li|h\d|pre)>', '\n', t); print(n['title']); print(html.unescape(re.sub(r'<[^>]+>', '', t)))
elif a[0] == 'put':
    n = find(a[1]); body = md2html(re.sub(r'^# .*\n', '', open(a[2]).read(), count=1))
    if not n:
        n = call('POST', '/create-note', {'parentNoteId': ROOT, 'title': a[1], 'type': 'text', 'content': body})['note']
    else:
        call('PUT', '/notes/%s/content' % n['noteId'], body.encode(), 'text/plain')
    print('ok', n['noteId'], a[1])
elif a[0] == 'rm':
    n = find(a[1]); call('DELETE', '/notes/' + n['noteId']); print('deleted', n['title'])
elif a[0] == 'search':
    for n in call('GET', '/notes?search=' + urllib.parse.quote(a[1]))['results']: print(n['noteId'], n['title'])
