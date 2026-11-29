from copy import deepcopy
from typing import Literal, Optional, Tuple, TypedDict, Union
from urllib.parse import quote


DEFAULT_METHOD_VERSION = '2026-03-30'
DEFAULT_TIMEOUT: float = 80.0

EnvironmentLiterals = Literal[
    'dev',
    'sandbox',
    'production'
]

Environments = [
    'dev',
    'sandbox',
    'production'
]

TimeoutType = Union[float, Tuple[float, float]]


class ConfigurationOpts(TypedDict, total=False):
    api_key: str
    env: Optional[EnvironmentLiterals]
    base_url: Optional[str]
    method_version: Optional[str]
    timeout: Optional[TimeoutType]


def _encode_path_segments(path: str) -> str:
    encoded = []
    for part in str(path).split('/'):
        if part in ('', '.'):
            continue
        if part == '..':
            raise ValueError('Invalid path segment: ..')
        encoded.append(quote(part, safe=''))
    return '/'.join(encoded)


class Configuration:
    api_key: str
    url: str
    env: EnvironmentLiterals
    method_version: str
    timeout: Optional[TimeoutType]

    def __init__(self, opts: ConfigurationOpts):
        url = opts.get('base_url') or 'https://{env}.methodfi.com'

        self.__validate(opts)
        self.env = opts['env']  # type: ignore
        self.api_key = opts.get('api_key', '')
        self.url = url.format(env=self.env)
        self.method_version = opts.get('method_version') or DEFAULT_METHOD_VERSION
        self.timeout = opts['timeout'] if 'timeout' in opts else DEFAULT_TIMEOUT

    def add_path(self, path: str):
        copy = deepcopy(self)
        encoded = _encode_path_segments(path)
        copy.url = '{url}/{path}'.format(url=self.url.rstrip('/'), path=encoded) if encoded else self.url.rstrip('/')
        return copy

    @staticmethod
    def __validate(opts):
        if opts.get('env') not in Environments:
            raise KeyError('Invalid env: {env}'.format(env=opts.get('env')))

        if 'api_key' not in opts:
            raise KeyError('Missing key: api_key')
