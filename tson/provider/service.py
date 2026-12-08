"""Use cases with injectable transport; the host owns audio, storage and UI."""
import re
from .parsing import FILTERS, page, nodes, text
from .transport import Transport


class MusicService:
    def __init__(self, transport=None):
        self.transport = transport or Transport()

    def search(self, query, kind='songs', continuation=''):
        if kind not in FILTERS or not isinstance(query, str) or not 1 <= len(query.strip()) <= 200:
            raise ValueError('Elegí una categoría y una búsqueda de hasta 200 caracteres.')
        if not isinstance(continuation, str) or len(continuation) > 8192:
            raise ValueError('Página de búsqueda inválida.')
        body = {'continuation': continuation} if continuation else {'query': query.strip(), 'params': FILTERS[kind]}
        return page(self.transport.call('search', body))

    def browse(self, identifier, continuation=''):
        if not re.fullmatch(r'(?:UC|MPRE|VL|MPSP)[\w-]{1,195}', str(identifier)) or len(continuation) > 8192:
            raise ValueError('Álbum o artista inválido.')
        value = self.transport.call('browse', {'continuation': continuation} if continuation else {'browseId': identifier})
        if identifier.startswith('MPRE') and not continuation:
            header = next(nodes(value, 'musicResponsiveHeaderRenderer'), {})
            shelf = next(nodes(value, 'musicShelfRenderer'), {})
            result = page({'contents': shelf})
            artist = text(header.get('straplineTextOne', {}))
            thumbs = next(nodes(header.get('thumbnail', {}), 'thumbnails'), [])
            for item in result['results']:
                item['artist'] = artist or item['artist']
                item['artwork'] = item['artwork'] or (thumbs[-1].get('url', '') if thumbs else '')
            result['title'] = text(header.get('title', {}))
            return result
        return page(value)

    def lyrics(self, video):
        if not re.fullmatch(r'[\w-]{11}', str(video)):
            raise ValueError('Tema inválido.')
        watch = self.transport.call('next', {'videoId': video})
        identifier = next((v for v in nodes(watch, 'browseId') if isinstance(v, str) and v.startswith('MPLY')), None)
        if not identifier:
            return {'plain': '', 'lines': [], 'source': 'youtube-music'}
        result = self.transport.call('browse', {'browseId': identifier})
        texts = []
        for shelf in nodes(result, 'musicDescriptionShelfRenderer'):
            texts.extend(run.get('text', '') for run in shelf.get('description', {}).get('runs', []))
        return {'plain': ''.join(texts)[:120000], 'lines': [], 'source': 'youtube-music'}
