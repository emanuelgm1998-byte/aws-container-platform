import importlib.util
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen

from container_platform.common import ROOT


class HTTPTest(unittest.TestCase):
    def test_health_and_readiness(self):
        spec=importlib.util.spec_from_file_location("reference",ROOT/"examples/sample-api/src/app.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with ThreadingHTTPServer(("127.0.0.1",0),module.Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                for route in ("health","ready"):
                    with urlopen(f"http://127.0.0.1:{server.server_port}/{route}",timeout=3) as reply:
                        self.assertEqual(reply.status,200)
            finally:
                server.shutdown()
                thread.join()
