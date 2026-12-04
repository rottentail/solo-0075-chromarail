from http.server import ThreadingHTTPServer

from .http import Handler
from .workstation import Workstation


class StationServer(ThreadingHTTPServer):
    def __init__(self, port, root):
        self.workstation = Workstation(root)
        super().__init__(('127.0.0.1', port), Handler)
