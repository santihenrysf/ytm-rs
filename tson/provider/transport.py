"""Anonymous InnerTube transport; adapted from src/ytmapi.rs. No account cookies."""
import json
import re
import threading
import time
import urllib.error
import urllib.request


class MusicError(RuntimeError):
    code = 502


class Transport:
    ORIGIN = 'https://music.youtube.com'
    UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
    MAX_BYTES = 8 * 1024 * 1024

    def __init__(self, opener=None, clock=time.monotonic):
        self.open = opener or urllib.request.urlopen
        self.clock = clock
        self.version = None
        self.expires = 0
        self.retry_at = 0
        self.lock = threading.RLock()

    def read(self, request):
        try:
            with self.open(request, timeout=15) as response:
                data = response.read(self.MAX_BYTES + 1)
                if len(data) > self.MAX_BYTES:
                    raise MusicError('YouTube Music devolvió una respuesta demasiado grande.')
                return data.decode('utf-8')
        except urllib.error.HTTPError as error:
            if error.code in (429, 503):
                self.retry_at = self.clock() + 60
            raise MusicError('YouTube Music no está disponible. Reintentá más tarde.') from error
        except (OSError, UnicodeError) as error:
            raise MusicError('No se pudo conectar con YouTube Music.') from error

    def call(self, endpoint, body):
        if endpoint not in ('search', 'browse', 'next'):
            raise ValueError('Operación de YouTube Music inválida.')
        with self.lock:
            if self.clock() < self.retry_at:
                raise MusicError('Esperá un minuto antes de consultar YouTube Music otra vez.')
            if not self.version or self.clock() >= self.expires:
                html = self.read(urllib.request.Request(self.ORIGIN, headers={'User-Agent': self.UA}))
                match = re.search(r'"INNERTUBE_CLIENT_VERSION"\s*:\s*"([^"]+)"', html)
                if not match:
                    self.retry_at = self.clock() + 60
                    raise MusicError('No se pudo identificar la versión de YouTube Music.')
                self.version = match[1]
                self.expires = self.clock() + 86400
            context = {'client': {'clientName': 'WEB_REMIX', 'clientVersion': self.version, 'hl': 'es'}}
            request = urllib.request.Request(self.ORIGIN + '/youtubei/v1/' + endpoint + '?prettyPrint=false',
                data=json.dumps({**body, 'context': context}).encode(), headers={
                    'Content-Type': 'application/json', 'Origin': self.ORIGIN,
                    'User-Agent': self.UA, 'X-YouTube-Client-Name': '67',
                    'X-YouTube-Client-Version': self.version})
            try:
                return json.loads(self.read(request))
            except ValueError as error:
                raise MusicError('YouTube Music devolvió datos inválidos.') from error
