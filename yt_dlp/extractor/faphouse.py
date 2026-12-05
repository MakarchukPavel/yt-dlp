import re

from .common import InfoExtractor
from ..utils import ExtractorError, int_or_none, url_or_none


class FaphouseIE(InfoExtractor):
    _VALID_URL = r'https?://(?:[a-z]+\.)?faphouse\.com/videos/(?P<id>[\w-]+)'
    _TESTS = [{
        'url': 'https://ru.faphouse.com/videos/uncensored-tight-pussy-wild-IglxnA',
        'info_dict': {
            'id': 'IglxnA',
            'display_id': 'uncensored-tight-pussy-wild-IglxnA',
            'ext': 'mp4',
            'title': str,
            'thumbnail': r're:https?://.+',
            'age_limit': 18,
        },
        'params': {'skip_download': True},
        'skip': 'Requires a logged-in Faphouse member session (use --cookies / --cookies-from-browser)',
    }]

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage = self._download_webpage(url, display_id)

        # The signed HLS playlist template is embedded in the page (a <link> preload) as
        #   https://video-<cdn>.flixcdn.com/<signature>,<expiry>/media=hls4/multi=<WxH:q,...>/<h>/<hash>/format/_TPL_.mp4.m3u8
        # It is only present (with a valid signature) when the page is fetched with a logged-in
        # member's cookies; `_TPL_` is a quality placeholder the player substitutes per rendition.
        template = self._search_regex(
            r'(https://video-[a-z0-9]+\.flixcdn\.com/[^"\'\s]+?/format/_TPL_\.mp4\.m3u8)',
            webpage, 'HLS template', default=None)
        if not template:
            if re.search(r'paywall|/join\b|member-sign-in', webpage):
                self.raise_login_required(
                    'This video requires a Faphouse member session (use --cookies or --cookies-from-browser)')
            raise ExtractorError('Could not find the video stream URL on the page', expected=True)

        # The real, stable video hash is the last path token before /format/ (…/<hash>/format/…).
        video_id = self._search_regex(
            r'/([A-Za-z0-9]+)/format/_TPL_\.mp4\.m3u8', template, 'id', default=display_id)

        # Qualities are enumerated in the URL itself (multi=426x240:240,854x480:480,1280x720:720);
        # each `format/<quality>.mp4.m3u8` is a separate single-rendition media playlist.
        formats = []
        multi = self._search_regex(r'multi=([^/]+)', template, 'qualities', default='')
        for resolution, quality in re.findall(r'(\d+x\d+):(\w+)', multi):
            width, height = resolution.split('x')
            formats.append({
                'url': template.replace('_TPL_', quality),
                'format_id': f'hls-{height}',
                'ext': 'mp4',
                'protocol': 'm3u8_native',
                'width': int_or_none(width),
                'height': int_or_none(height),
            })
        if not formats:
            # Fallback: let the HLS parser handle whatever the default rendition resolves to.
            formats = self._extract_m3u8_formats(
                template.replace('_TPL_', '720'), video_id, 'mp4', m3u8_id='hls', fatal=False)

        return {
            'id': video_id,
            'display_id': display_id,
            'title': self._og_search_title(webpage, default=None) or self._html_extract_title(webpage),
            'thumbnail': url_or_none(self._og_search_thumbnail(webpage, default=None)),
            'description': self._og_search_description(webpage, default=None),
            'age_limit': 18,
            'formats': formats,
        }
