import json
import time
from importlib.metadata import PackageNotFoundError, version as pkg_version
from typing import Any, Dict, Generic, List, Literal, Optional, TypedDict, TypeVar, Union
from urllib.parse import quote

import requests

from method.configuration import Configuration, TimeoutType
from method.errors import MethodError
from method.version import __version__


def _sdk_version() -> str:
    try:
        return pkg_version('method-python')
    except PackageNotFoundError:
        return __version__


ResourceStatusLiterals = Literal[
    'completed',
    'in_progress',
    'pending',
    'failed'
]

T = TypeVar('T')

_HTTP_METHODS = {'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'}


class HttpClient:
    """Lightweight requests.Session-backed HTTP client supporting URL path chaining."""

    def __init__(
        self,
        base_url: str,
        headers: Optional[Dict[str, str]] = None,
        session: Optional[requests.Session] = None,
        timeout: Optional[TimeoutType] = None,
    ):
        self._base_url = base_url.rstrip('/')
        self._session = session if session is not None else requests.Session()
        self._timeout = timeout
        if headers:
            self._session.headers.update(headers)

    @property
    def session(self) -> requests.Session:
        return self._session

    @property
    def url(self) -> str:
        return self._base_url

    def _join(self, *segments: Any) -> str:
        parts = [self._base_url]
        for segment in segments:
            for part in str(segment).split('/'):
                if part in ('', '.'):
                    continue
                if part == '..':
                    raise ValueError('Invalid path segment: ..')
                parts.append(quote(part, safe=''))
        return '/'.join(parts)

    def __call__(self, *segments: Any) -> 'HttpClient':
        return HttpClient(self._join(*segments), session=self._session, timeout=self._timeout)

    def __getattr__(self, name: str) -> Any:
        if name.startswith('_'):
            raise AttributeError(name)
        upper = name.upper()
        if upper in _HTTP_METHODS:
            def _dispatch(**kwargs: Any) -> requests.Response:
                if self._timeout is not None and 'timeout' not in kwargs:
                    kwargs['timeout'] = self._timeout
                return self._session.request(upper, self._base_url, **kwargs)
            return _dispatch
        return self(name)


class LastResponse:
    def __init__(self, response: Any):
        self.request_id = response.headers.get('idem-request-id', None)
        self.idempotency_status = response.headers.get('idem-status', None)
        req = getattr(response, 'request', None)
        self.method = getattr(req, 'method', None)
        self.path = getattr(req, 'path_url', None)
        self.status = response.status_code
        self.request_start_time = None
        self.request_end_time = None
        self.pagination = self._extract_pagination_info(response.headers)

    def _extract_pagination_info(self, headers: Any) -> Dict[str, Any]:
        pagination: Dict[str, Any] = {}
        if headers.get('pagination-page'):
            pagination['page'] = headers.get('pagination-page')
        if headers.get('pagination-page-count'):
            pagination['page_count'] = headers.get('pagination-page-count')
        if headers.get('pagination-page-limit'):
            pagination['page_limit'] = headers.get('pagination-page-limit')
        if headers.get('pagination-total-count'):
            pagination['total_count'] = headers.get('pagination-total-count')
        if headers.get('pagination-page-cursor-next'):
            pagination['next_page'] = headers.get('pagination-page-cursor-next')
        if headers.get('pagination-page-cursor-prev'):
            pagination['previous_page'] = headers.get('pagination-page-cursor-prev')
        return pagination

    def to_dict(self):
        return {
            'request_id': self.request_id,
            'idempotency_status': self.idempotency_status,
            'method': self.method,
            'path': self.path,
            'status': self.status,
            'request_start_time': self.request_start_time,
            'request_end_time': self.request_end_time,
            'pagination': self.pagination
        }

    def __str__(self):
        return str(self.to_dict())

    def __repr__(self):
        return self.__str__()


class MethodResponse(Generic[T]):
    def __init__(self, data: T, last_response: LastResponse):
        self._data = data
        self._last_response = last_response

    @property
    def last_response(self) -> LastResponse:
        return self._last_response

    def __getattr__(self, name):
        if isinstance(self._data, dict) and name in self._data:
            return self._data[name]
        raise AttributeError(f"'MethodResponse' object has no attribute '{name}'")

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, item):
        if self._data is None:
            return False
        return item in self._data

    def __repr__(self):
        return repr(self._data)

    def __str__(self):
        return str(self._data)

    def __eq__(self, other):
        if isinstance(other, MethodResponse):
            return self._data == other._data
        return self._data == other

    def get(self, key, default=None):
        return self._data.get(key, default)

    def keys(self):
        return self._data.keys()

    def values(self):
        return self._data.values()

    def items(self):
        return self._data.items()

    def to_dict(self):
        return self._data

    def finalize_response(self, request_start_time: Optional[int] = None, request_end_time: Optional[int] = None):
        if request_start_time is not None:
            self._last_response.request_start_time = request_start_time
        if request_end_time is not None:
            self._last_response.request_end_time = request_end_time


class RequestOpts(TypedDict, total=False):
    idempotency_key: Optional[str]
    prefer: Optional[str]


class ResourceListOpts(TypedDict, total=False):
    from_date: Optional[str]
    to_date: Optional[str]
    page: Optional[Union[int, str]]
    page_limit: Optional[Union[int, str]]
    page_cursor: Optional[Union[int, str]]


class Resource:
    config: Configuration
    client: HttpClient

    def __init__(self, config: Configuration):
        self.config = config
        self.client = HttpClient(
            config.url,
            headers={
                'Authorization': 'Bearer {token}'.format(token=config.api_key),
                'Content-Type': 'application/json',
                'User-Agent': 'Method-Python/v{version}'.format(version=_sdk_version()),
                'method-version': config.method_version,
            },
            timeout=config.timeout,
        )

    def _raise_for_error_response(self, raw_response: Any) -> None:
        try:
            body = raw_response.json()
        except ValueError:
            body = None
        data = body.get('data') if isinstance(body, dict) else None
        error = data.get('error') if isinstance(data, dict) else None
        if not isinstance(error, dict) and isinstance(body, dict) and isinstance(body.get('error'), dict):
            error = body['error']
        if not isinstance(error, dict):
            status = raw_response.status_code
            error = {
                'type': (
                    'INVALID_AUTHORIZATION'
                    if status in (401, 403)
                    else ('INVALID_REQUEST' if status < 500 else 'API_ERROR')
                ),
                'sub_type': 'HTTP_%d' % status,
                'message': (raw_response.text or getattr(raw_response, 'reason', None) or '')[:500],
                'code': status,
            }
        raise MethodError.generate(error)

    def _make_request(
        self,
        method: str,
        path: Optional[str] = None,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        headers: Optional[Dict[str, str]] = None,
        raw: bool = False,
        download: bool = False,
        download_bytes: bool = False,
    ) -> Any:
        if download or download_bytes:
            client_path = self.client(path).download if path else self.client.download
        else:
            client_path = self.client if not path else self.client(path)

        request_method = getattr(client_path, method)

        options: Dict[str, Any] = {}
        if data is not None:
            options['data'] = json.dumps(data)
        # Automatically appends '[]' to list-type query params (e.g., 'expand')
        # so callers can pass lists naturally without manual bracket formatting.
        if params:
            fixed: Dict[str, Any] = {}
            for k, v in params.items():
                if isinstance(v, list):
                    fixed[f'{k}[]'] = v
                else:
                    fixed[k] = v
            options['params'] = fixed

        if headers:
            options['headers'] = headers

        if self.config.timeout is not None:
            options['timeout'] = self.config.timeout

        request_start_time = int(time.time() * 1000)
        raw_response = request_method(**options)
        request_end_time = int(time.time() * 1000)

        last_response = LastResponse(raw_response)

        if not raw_response.ok:
            self._raise_for_error_response(raw_response)

        if download_bytes:
            return raw_response.content
        if download:
            return raw_response.text

        if raw_response.status_code == 204 or not raw_response.content:
            payload: Any = None
        else:
            try:
                body = raw_response.json()
            except ValueError:
                self._raise_for_error_response(raw_response)
                return None  # unreachable
            payload = body if raw else (body.get('data') if isinstance(body, dict) else body)

        response: MethodResponse[Any] = MethodResponse(payload, last_response)
        response.finalize_response(request_start_time, request_end_time)
        return response

    def _build_request_opts_headers(self, request_opts: Optional[RequestOpts]) -> Dict[str, str]:
        headers: Dict[str, str] = {}
        if request_opts and request_opts.get('idempotency_key'):
            headers['Idempotency-Key'] = str(request_opts['idempotency_key'])
        if request_opts and request_opts.get('prefer'):
            headers['Prefer'] = str(request_opts['prefer'])
        return headers

    @MethodError.catch
    def _get_raw(self) -> MethodResponse[T]:
        return self._make_request('GET', raw=True)

    @MethodError.catch
    def _get(self, headers: Optional[Dict[str, str]] = None) -> MethodResponse[T]:
        return self._make_request('GET', headers=headers)

    @MethodError.catch
    def _get_with_id(self, _id: str) -> MethodResponse[T]:
        return self._make_request('GET', path=_id)

    @MethodError.catch
    def _get_with_params(self, params: Dict) -> MethodResponse[T]:
        return self._make_request('GET', params=params)

    @MethodError.catch
    def _get_with_sub_path(self, path: str) -> MethodResponse[T]:
        return self._make_request('GET', path=path)

    @MethodError.catch
    def _get_with_sub_path_and_params(self, path: str, params: Optional[Dict] = None) -> MethodResponse[T]:
        return self._make_request('GET', path=path, params=params)

    @MethodError.catch
    def _list(self, params: Optional[Dict] = None, headers: Optional[Dict[str, str]] = None) -> MethodResponse[List[T]]:
        return self._make_request('GET', params=params, headers=headers)

    @MethodError.catch
    def _create(self, data: Dict, params: Optional[Dict] = None, request_opts: Optional[RequestOpts] = None) -> MethodResponse[T]:
        headers = self._build_request_opts_headers(request_opts)
        return self._make_request('POST', data=data, headers=headers, params=params)

    @MethodError.catch
    def _create_with_sub_path(self, path: str, data: Dict, request_opts: Optional[RequestOpts] = None) -> MethodResponse[T]:
        headers = self._build_request_opts_headers(request_opts)
        return self._make_request('POST', path=path, data=data, headers=headers)

    @MethodError.catch
    def _update_with_id(self, _id: str, data: Dict, request_opts: Optional[RequestOpts] = None) -> MethodResponse[T]:
        headers = self._build_request_opts_headers(request_opts)
        return self._make_request('PUT', path=_id, data=data, headers=headers)

    @MethodError.catch
    def _update(self, data: Dict) -> MethodResponse[T]:
        return self._make_request('PUT', data=data)

    @MethodError.catch
    def _patch_with_id(self, _id: str, data: Dict) -> MethodResponse[T]:
        return self._make_request('PATCH', path=_id, data=data)

    @MethodError.catch
    def _update_with_sub_path(self, path: str, data: Dict) -> MethodResponse[T]:
        return self._make_request('PUT', path=path, data=data)

    @MethodError.catch
    def _delete(self, _id: Optional[str] = None, headers: Optional[Dict[str, str]] = None, request_opts: Optional[RequestOpts] = None) -> MethodResponse[T]:
        req_headers = self._build_request_opts_headers(request_opts)
        if headers:
            req_headers.update(headers)
        return self._make_request('DELETE', path=_id, headers=req_headers or None)

    @MethodError.catch
    def _delete_with_sub_path(self, path: str) -> MethodResponse[T]:
        return self._make_request('DELETE', path=path)

    @MethodError.catch
    def _download(self, _id: str) -> str:
        return self._make_request('GET', path=_id, download=True)

    @MethodError.catch
    def _download_bytes(self, _id: str) -> bytes:
        return self._make_request('GET', path=_id, download_bytes=True)

    @MethodError.catch
    def _post_with_id(self, _id: str, data: Dict, request_opts: Optional[RequestOpts] = None) -> MethodResponse[T]:
        headers = self._build_request_opts_headers(request_opts)
        return self._make_request('POST', path=_id, data=data, headers=headers)
