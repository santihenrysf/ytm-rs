import unittest
from provider import MusicService
from provider.parsing import FILTERS, page


def track(identifier='9QGl5VUX0sw'):
    return {'musicResponsiveListItemRenderer': {
        'playlistItemData': {'videoId': identifier},
        'flexColumns': [{'musicResponsiveListItemFlexColumnRenderer': {'text': {'runs': [{'text': 'Track'}]}}}],
        'fixedColumns': [{'musicResponsiveListItemFixedColumnRenderer': {'text': {'simpleText': '7:18'}}}]}}


class Transport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def call(self, route, body):
        self.calls.append((route, body))
        return self.responses.pop(0)


class ProviderTests(unittest.TestCase):
    def test_search_uses_each_upstream_filter(self):
        for kind, parameter in FILTERS.items():
            transport = Transport([{'contents': [track(), track()]}])
            result = MusicService(transport).search('Viagra Boys', kind)
            self.assertEqual(transport.calls[0][1]['params'], parameter)
            self.assertEqual(len(result['results']), 1)
            self.assertEqual(result['results'][0]['duration'], 438)

    def test_invalid_requests_never_use_transport(self):
        service = MusicService(Transport([]))
        for action in (lambda: service.search(''), lambda: service.search('x', 'videos'),
                       lambda: service.browse('https://evil.example'), lambda: service.lyrics('bad')):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(service.transport.calls, [])

    def test_album_omits_recommendations_and_supplies_artist(self):
        transport = Transport([{'contents': [
            {'musicResponsiveHeaderRenderer': {'title': {'simpleText': 'Album'}, 'straplineTextOne': {'simpleText': 'Artist'}}},
            {'musicShelfRenderer': {'contents': [track()]}},
            {'musicCarouselShelfRenderer': {'contents': [track('abcdefghijkl'[:11])]}}]}])
        result = MusicService(transport).browse('MPRE_album')
        self.assertEqual(len(result['results']), 1)
        self.assertEqual(result['results'][0]['artist'], 'Artist')
        self.assertEqual(result['title'], 'Album')

    def test_continuation_and_unsafe_thumbnail(self):
        raw = track()
        raw['musicResponsiveListItemRenderer']['thumbnail'] = {'thumbnails': [{'url': 'http://unsafe.example/a'}]}
        response = {'continuationContents': {'contents': [raw], 'nextContinuationData': {'continuation': 'next'}}}
        transport = Transport([response])
        result = MusicService(transport).search('x', continuation='previous')
        self.assertEqual(transport.calls[0][1], {'continuation': 'previous'})
        self.assertEqual(result['continuation'], 'next')
        self.assertEqual(result['results'][0]['artwork'], '')

    def test_plain_lyrics_do_not_claim_synchronization(self):
        transport = Transport([{'browseId': 'MPLY_test'}, {'musicDescriptionShelfRenderer': {'description': {'runs': [{'text': 'Words'}]}}}])
        result = MusicService(transport).lyrics('9QGl5VUX0sw')
        self.assertEqual(result['plain'], 'Words')
        self.assertEqual(result['lines'], [])


if __name__ == '__main__':
    unittest.main()
