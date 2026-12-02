"""cleanUrls 흉내: /subsidy -> subsidy.html, / -> index.html. 사용: python3 devserver.py PORT ROOT"""
import http.server, os, sys
port, root = int(sys.argv[1]), sys.argv[2]
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split('?')[0].split('#')[0]
        if p == '/': p = '/index.html'
        if p == '/cert': p = '/cert.html'
        full = os.path.join(root, p.lstrip('/'))
        if not os.path.exists(full) and os.path.exists(full + '.html'):
            p = p + '.html'
        return os.path.join(root, p.lstrip('/'))
    def log_message(self, *a): pass
os.chdir(root)
http.server.ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
