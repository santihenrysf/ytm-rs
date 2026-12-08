"""Pure response adapters derived from src/ytm.rs; never download or mutate tracks."""
import re


FILTERS = {
    'songs': 'EgWKAQIIAWoQEAMQBBAJEAoQBRAREBAQFQ%3D%3D',
    'albums': 'EgWKAQIYAWoQEAMQBBAJEAoQBRAREBAQFQ%3D%3D',
    'artists': 'EgWKAQIgAWoQEAMQBBAJEAoQBRAREBAQFQ%3D%3D',
}


def nodes(value, key):
    if isinstance(value, dict):
        if key in value:
            yield value[key]
        for child in value.values():
            yield from nodes(child, key)
    elif isinstance(value, list):
        for child in value:
            yield from nodes(child, key)


def text(value):
    return value.get('simpleText') or ''.join(run.get('text', '') for run in value.get('runs', []))


def row(value):
    cols = [col.get('musicResponsiveListItemFlexColumnRenderer', {}).get('text', {}) for col in value.get('flexColumns', [])]
    title = text(cols[0]) if cols else text(value.get('title', {}))
    if not title:
        return None
    endpoint = value.get('navigationEndpoint', {})
    video = value.get('playlistItemData', {}).get('videoId')
    if not video:
        video = next(nodes(cols[:1], 'videoId'), None) or endpoint.get('watchEndpoint', {}).get('videoId')
    browse = endpoint.get('browseEndpoint', {}).get('browseId')
    thumbs = next(nodes(value.get('thumbnail', {}), 'thumbnails'), [])
    artwork = thumbs[-1].get('url', '') if thumbs else ''
    if not artwork.startswith('https://'):
        artwork = ''
    detail = ' · '.join(text(col) for col in cols[1:]) or text(value.get('subtitle', {}))
    if video and re.fullmatch(r'[\w-]{11}', video):
        artist_runs = [run for col in cols[1:] for run in col.get('runs', [])
                       if run.get('navigationEndpoint', {}).get('browseEndpoint', {}).get('browseId', '').startswith('UC')]
        artist = ' & '.join(dict.fromkeys(run.get('text', '') for run in artist_runs))
        if not artist:
            artist = detail.split(' • ')[0]
        duration = next((text(col.get('musicResponsiveListItemFixedColumnRenderer', {}).get('text', {}))
                         for col in value.get('fixedColumns', [])), '')
        matches = re.findall(r'(?<!\d)(?:\d+:)?\d{1,2}:\d{2}(?!\d)', duration or detail)
        seconds = 0
        for part in (matches[-1].split(':') if matches else []):
            seconds = seconds * 60 + int(part)
        return {'kind': 'track', 'id': video, 'title': title, 'artist': artist,
                'duration': seconds, 'artwork': artwork, 'provider': 'YouTube Music',
                'url': 'https://www.youtube.com/watch?v=' + video}
    if browse and re.fullmatch(r'[\w-]{2,200}', browse):
        return {'kind': 'artist' if browse.startswith('UC') else 'album', 'id': browse,
                'title': title, 'artist': detail, 'artwork': artwork}
    return None


def page(value):
    items = []
    seen = set()
    for renderer in ('musicResponsiveListItemRenderer', 'musicTwoRowItemRenderer'):
        for raw in nodes(value.get('contents', value.get('continuationContents', value.get('onResponseReceivedActions', {}))), renderer):
            item = row(raw)
            if item and (item['kind'], item['id']) not in seen:
                seen.add((item['kind'], item['id']))
                items.append(item)
    tokens = list(nodes(value, 'nextContinuationData'))
    tokens += list(nodes(value, 'continuationCommand'))
    continuation = next((token.get('continuation') or token.get('token') for token in tokens if isinstance(token, dict)), None)
    return {'results': items[:200], 'continuation': continuation}
