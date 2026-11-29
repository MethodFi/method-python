from copy import deepcopy
from typing import TypedDict, Optional, Literal


DEFAULT_METHOD_VERSION = '2026-03-30'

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


class ConfigurationOpts(TypedDict, total=False):
    api_key: str
    env: Optional[EnvironmentLiterals]
    base_url: Optional[str]
    method_version: Optional[str]


class Configuration:
    api_key: str
    url: str
    env: EnvironmentLiterals
    method_version: str

    def __init__(self, opts: ConfigurationOpts):
        url = opts.get('base_url') or 'https://{env}.methodfi.com'

        self.__validate(opts)
        self.env = opts.get('env', 'dev')  # type: ignore
        self.api_key = opts.get('api_key', '')
        self.url = url.format(env=self.env)
        self.method_version = opts.get('method_version') or DEFAULT_METHOD_VERSION

    def add_path(self, path: str):
        copy = deepcopy(self)
        copy.url = '{url}/{path}'.format(url=self.url.rstrip('/'), path=path.lstrip('/'))
        return copy

    @staticmethod
    def __validate(opts):
        if opts.get('env') not in Environments:
            raise KeyError('Invalid env: {env}'.format(env=opts.get('env')))

        if 'api_key' not in opts:
            raise KeyError('Missing key: api_key')
