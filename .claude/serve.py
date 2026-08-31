import http.server
import functools
import os

os.chdir("/Users/michalcervinka/Downloads/public_html")
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory="/Users/michalcervinka/Downloads/public_html")
httpd = http.server.ThreadingHTTPServer(("0.0.0.0", 8787), handler)
print("serving at 8787")
httpd.serve_forever()
