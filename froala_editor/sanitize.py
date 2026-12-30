"""Optional server-side cleaning of the HTML a FroalaField stores.

Off unless FROALA_SANITIZE_HTML = True. Needs nh3: pip install "django-froala-editor[sanitize]".
FROALA_SANITIZE_OPTIONS (a dict) overrides any of the nh3.clean() arguments below.
FROALA_SANITIZE_IFRAME_HOSTS lists the hosts an <iframe> may load from (the editor's video embeds).
"""
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

try:
    import nh3
except ImportError:  # optional dependency
    nh3 = None

# What the editor itself produces: formatting, lists, links, images, tables and video.
TAGS = {
    'a', 'abbr', 'b', 'blockquote', 'br', 'caption', 'code', 'col', 'colgroup', 'dd', 'del', 'div', 'dl', 'dt',
    'em', 'figcaption', 'figure', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'hr', 'i', 'img', 'ins', 'kbd', 'li', 'mark',
    'ol', 'p', 'pre', 'q', 's', 'small', 'source', 'span', 'strike', 'strong', 'sub', 'sup', 'table', 'tbody', 'td',
    'tfoot', 'th', 'thead', 'tr', 'tt', 'u', 'ul', 'video', 'wbr', 'iframe',
}

ATTRIBUTES = {
    # No id or name: stored content must not be able to shadow the page's own elements or variables.
    '*': {'class', 'style', 'title', 'dir', 'lang'},
    'a': {'href', 'target', 'rel'},
    'img': {'src', 'alt', 'width', 'height'},
    'video': {'src', 'controls', 'width', 'height', 'poster'},
    'source': {'src', 'type'},
    'iframe': {'src', 'width', 'height', 'frameborder', 'allowfullscreen', 'allow'},
    'td': {'colspan', 'rowspan'},
    'th': {'colspan', 'rowspan', 'scope'},
    'col': {'span'},
    'colgroup': {'span'},
    'ol': {'start', 'type'},
    'blockquote': {'cite'},
}

# data: is allowed through here only so attribute_filter can keep it on <img src>.
URL_SCHEMES = {'http', 'https', 'mailto', 'tel', 'data'}

# Where the editor's video plugin embeds from.
IFRAME_HOSTS = (
    'www.youtube.com', 'youtube.com', 'www.youtube-nocookie.com',
    'player.vimeo.com', 'vimeo.com', 'www.vimeo.com',  # event embeds stay on vimeo.com
    'www.dailymotion.com', 'geo.dailymotion.com', 'www.loom.com', 'rutube.ru', 'play.vidyard.com',
)

DATA_IMAGE_PREFIXES = ('data:image/png;', 'data:image/jpeg;', 'data:image/jpg;', 'data:image/gif;', 'data:image/webp;')


def iframe_hosts():
    return {host.lower() for host in getattr(settings, 'FROALA_SANITIZE_IFRAME_HOSTS', IFRAME_HOSTS)}


def filter_attribute(tag, attribute, value):
    """nh3 attribute_filter: return the value to keep it, None to drop it."""
    if value.strip().lower().startswith('data:'):
        # Base64 images the editor inserts; never data: anywhere else, and never SVG.
        if tag == 'img' and attribute == 'src' and value.strip().lower().startswith(DATA_IMAGE_PREFIXES):
            return value
        return None
    if tag == 'iframe' and attribute == 'src':
        parts = urlsplit(value.strip())
        # netloc, not hostname: in https://evil.example\@www.youtube.com/ hostname is www.youtube.com,
        # but a browser reads the backslash as a slash and loads evil.example.
        if parts.scheme != 'https' or parts.netloc.lower() not in iframe_hosts():
            return None
    return value


def is_enabled():
    return bool(getattr(settings, 'FROALA_SANITIZE_HTML', False))


def clean_html(value):
    """Return value cleaned when sanitising is on, otherwise unchanged."""
    if not is_enabled() or not isinstance(value, str) or not value:
        return value
    if nh3 is None:
        raise ImproperlyConfigured(
            'FROALA_SANITIZE_HTML is on but nh3 is not installed: pip install "django-froala-editor[sanitize]"')
    options = {
        'tags': TAGS,
        'clean_content_tags': {'script', 'style'},
        'attributes': ATTRIBUTES,
        'generic_attribute_prefixes': {'data-'},
        'url_schemes': URL_SCHEMES,
        'attribute_filter': filter_attribute,
        # rel is an allowed attribute, so nh3 must not also set it.
        'link_rel': None,
    }
    options.update(getattr(settings, 'FROALA_SANITIZE_OPTIONS', {}))
    return nh3.clean(value, **options)
