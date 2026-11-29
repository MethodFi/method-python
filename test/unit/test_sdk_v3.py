"""Comprehensive offline unit tests for method-python v3.0.0."""
import json
import sys
import typing
from unittest.mock import MagicMock, patch

import pytest
import requests

from method import (
    Method,
    MethodAuthorizationError,
    MethodError,
    MethodInternalError,
    MethodInvalidRequestError,
    __version__,
)
from method.configuration import DEFAULT_METHOD_VERSION, DEFAULT_TIMEOUT
from method.resource import HttpClient, MethodResponse
from method.resources.Opal.Token import (
    AccountFiltersAccountTypesLiterals,
    OpalModesLiterals,
    OpalTransactionsCreateOpts,
)
from method.resources.Payments.Payment import PaymentStatusesLiterals
from method.resources.Webhook import WebhookTypesLiterals


def make_response(
    body=None,
    *,
    status_code=200,
    reason='',
    headers=None,
    method='GET',
    path_url='/',
    raw_bytes=None,
    text=None,
):
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 400
    resp.reason = reason
    resp.headers = headers or {}
    req = MagicMock()
    req.method = method
    req.path_url = path_url
    resp.request = req

    if raw_bytes is not None:
        resp.content = raw_bytes
        resp.text = text if text is not None else raw_bytes.decode('utf-8', errors='replace')
        try:
            resp.json.return_value = json.loads(resp.text)
        except ValueError as exc:
            resp.json.side_effect = exc
    elif text is not None:
        resp.text = text
        resp.content = text.encode('utf-8')
        try:
            resp.json.return_value = json.loads(text)
        except ValueError as exc:
            resp.json.side_effect = exc
    elif status_code == 204 or body is None:
        resp.content = b''
        resp.text = ''
        resp.json.side_effect = ValueError('No JSON content')
    else:
        encoded = json.dumps(body).encode('utf-8')
        resp.content = encoded
        resp.text = encoded.decode('utf-8')
        resp.json.return_value = body

    return resp


class RequestRecorder:
    """Patches requests.Session.request and records every outbound call."""

    def __init__(self, responses=None):
        self.calls = []
        self._responses = list(responses) if responses is not None else []
        self._default = make_response({'success': True, 'data': {'id': 'obj_1'}, 'message': None})

    def _side_effect(self, session, method, url, **kwargs):
        merged_headers = dict(session.headers)
        if kwargs.get('headers'):
            merged_headers.update(kwargs['headers'])
        self.calls.append({
            'method': method,
            'url': url,
            'headers': merged_headers,
            'call_headers': kwargs.get('headers') or {},
            'params': kwargs.get('params'),
            'timeout': kwargs.get('timeout'),
            'data': json.loads(kwargs['data']) if 'data' in kwargs and kwargs['data'] is not None else None,
            'raw_data': kwargs.get('data'),
        })
        if self._responses:
            return self._responses.pop(0)
        return self._default

    def __enter__(self):
        self._patcher = patch.object(requests.Session, 'request', autospec=True, side_effect=self._side_effect)
        self._patcher.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._patcher.stop()


def test_no_hammock_dependency_and_requests_session_used():
    assert 'hammock' not in sys.modules
    client = Method(env='dev', api_key='sk_test_123')
    assert isinstance(client.entities.client, HttpClient)
    assert isinstance(client.entities.client.session, requests.Session)


def test_configuration_defaults_overrides_and_validation():
    assert __version__ == '3.0.0'
    assert DEFAULT_METHOD_VERSION == '2026-03-30'

    m_kwargs = Method(env='dev', api_key='sk_test')
    assert m_kwargs.entities.client.url == 'https://dev.methodfi.com/entities'
    assert m_kwargs.entities.client.session.headers['method-version'] == '2026-03-30'
    assert m_kwargs.entities.client.session.headers['Authorization'] == 'Bearer sk_test'
    assert m_kwargs.entities.client.session.headers['User-Agent'] == f'Method-Python/v{__version__}'

    m_dict = Method({'env': 'sandbox', 'api_key': 'sk_sbx', 'method_version': '2025-12-01'})
    assert m_dict.entities.client.url == 'https://sandbox.methodfi.com/entities'
    assert m_dict.entities.client.session.headers['method-version'] == '2025-12-01'

    m_base = Method(env='dev', api_key='sk_test', base_url='https://proxy.example.com/{env}')
    assert m_base.entities.client.url == 'https://proxy.example.com/dev/entities'

    with pytest.raises(KeyError, match='Invalid env'):
        Method(env='staging', api_key='sk_test')

    with pytest.raises(KeyError, match='Missing key: api_key'):
        Method(env='dev')


def test_httpclient_url_chaining():
    client = HttpClient('https://dev.methodfi.com/accounts/', headers={'X-Test': '1'})
    assert client.url == 'https://dev.methodfi.com/accounts'
    assert client('acc_123').url == 'https://dev.methodfi.com/accounts/acc_123'
    assert client('acc_123').preauth('preauth_1').url == 'https://dev.methodfi.com/accounts/acc_123/preauth/preauth_1'
    assert client('acc_123').download.url == 'https://dev.methodfi.com/accounts/acc_123/download'
    assert client('acc_123').session is client.session


def test_method_version_header_sent_and_overridable():
    m_default = Method(env='dev', api_key='sk_test')
    m_override = Method(env='dev', api_key='sk_test', method_version='2025-12-01')

    with RequestRecorder() as rec:
        m_default.ping()
        m_override.ping()

    assert rec.calls[0]['headers']['method-version'] == '2026-03-30'
    assert rec.calls[1]['headers']['method-version'] == '2025-12-01'


@pytest.mark.parametrize(
    'call_fn,expected_method,expected_url',
    [
        (
            lambda m: m.entities.create({'type': 'individual'}, request_opts={'idempotency_key': 'idem_1', 'prefer': 'respond-async'}),
            'POST',
            'https://dev.methodfi.com/entities',
        ),
        (
            lambda m: m.accounts.create({'holder_id': 'ent_1', 'ach': {'routing': '123456789', 'number': '1234', 'type': 'checking'}}, request_opts={'idempotency_key': 'idem_2'}),
            'POST',
            'https://dev.methodfi.com/accounts',
        ),
        (
            lambda m: m.payments.create({'amount': 1000, 'source': 'acc_1', 'destination': 'acc_2', 'description': 'Pay'}, request_opts={'idempotency_key': 'idem_3'}),
            'POST',
            'https://dev.methodfi.com/payments',
        ),
        (
            lambda m: m.reports.create({'type': 'payments.created.current'}, request_opts={'idempotency_key': 'idem_4'}),
            'POST',
            'https://dev.methodfi.com/reports',
        ),
        (
            lambda m: m.webhooks.create({'type': 'payment.update', 'url': 'https://example.com/wh'}, request_opts={'idempotency_key': 'idem_5'}),
            'POST',
            'https://dev.methodfi.com/webhooks',
        ),
        (
            lambda m: m.report_schedules.create({'type': 'payments.created.previous_day'}, request_opts={'idempotency_key': 'idem_6'}),
            'POST',
            'https://dev.methodfi.com/report_schedules',
        ),
        (
            lambda m: m.report_schedules.update('rpt_sch_1', {'email_recipients': ['a@b.com']}, request_opts={'idempotency_key': 'idem_7'}),
            'PUT',
            'https://dev.methodfi.com/report_schedules/rpt_sch_1',
        ),
        (
            lambda m: m.report_schedules.delete('rpt_sch_1', request_opts={'idempotency_key': 'idem_8'}),
            'DELETE',
            'https://dev.methodfi.com/report_schedules/rpt_sch_1',
        ),
        (
            lambda m: m.intents.create({'event': 'user.signed_up', 'identity': {'entity_id': 'ent_1'}}, request_opts={'idempotency_key': 'idem_9'}),
            'POST',
            'https://dev.methodfi.com/intents',
        ),
        (
            lambda m: m.accounts('acc_1').preauth.create({'purchase': {'amount': 5000}}, request_opts={'idempotency_key': 'idem_10'}),
            'POST',
            'https://dev.methodfi.com/accounts/acc_1/preauth',
        ),
    ],
)
def test_idempotency_key_sent_as_header_not_query_param(call_fn, expected_method, expected_url):
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        call_fn(m)

    assert len(rec.calls) == 1
    call = rec.calls[0]
    assert call['method'] == expected_method
    assert call['url'] == expected_url
    assert call['headers']['Idempotency-Key'].startswith('idem_')
    assert call['params'] is None or 'idempotency_key' not in call['params']


def test_attributes_create_zero_arg_and_with_opts():
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.entities('ent_1').attributes.create()
        m.entities('ent_1').attributes.create({'bundles': ['portfolio_intelligence']})
        m.accounts('acc_1').attributes.create()
        m.accounts('acc_1').attributes.create({'requested_attributes': ['utilization'], 'bundles': ['wallet_intelligence']})

    assert rec.calls[0]['method'] == 'POST'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/entities/ent_1/attributes'
    assert rec.calls[0]['data'] == {}

    assert rec.calls[1]['data'] == {'bundles': ['portfolio_intelligence']}

    assert rec.calls[2]['method'] == 'POST'
    assert rec.calls[2]['url'] == 'https://dev.methodfi.com/accounts/acc_1/attributes'
    assert rec.calls[2]['data'] == {}

    assert rec.calls[3]['data'] == {'requested_attributes': ['utilization'], 'bundles': ['wallet_intelligence']}


def test_withdraw_consent_default_and_custom_body_without_shared_default():
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.entities.withdraw_consent('ent_1')
        m.entities.withdraw_consent('ent_2', {'type': 'withdraw', 'reason': 'entity_withdrew_consent'})
        m.entities.withdraw_consent('ent_3', opts={'type': 'withdraw'}, request_opts={'idempotency_key': 'idem_wc'})
        m.accounts.withdraw_consent('acc_1')
        m.accounts.withdraw_consent('acc_2', {'type': 'withdraw', 'reason': 'holder_withdrew_consent'})

    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/entities/ent_1/consent'
    assert rec.calls[0]['data'] == {'type': 'withdraw', 'reason': 'entity_withdrew_consent'}
    assert rec.calls[1]['data'] == {'type': 'withdraw', 'reason': 'entity_withdrew_consent'}
    assert rec.calls[2]['data'] == {'type': 'withdraw'}
    assert rec.calls[2]['headers']['Idempotency-Key'] == 'idem_wc'
    assert rec.calls[3]['url'] == 'https://dev.methodfi.com/accounts/acc_1/consent'
    assert rec.calls[3]['data'] == {'type': 'withdraw', 'reason': 'holder_withdrew_consent'}
    assert rec.calls[4]['data'] == {'type': 'withdraw', 'reason': 'holder_withdrew_consent'}


def test_entities_retrieve_with_and_without_expand_params():
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.entities.retrieve('ent_1')
        m.entities.retrieve('ent_1', {'expand': ['connect', 'credit_score']})

    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/entities/ent_1'
    assert rec.calls[0]['params'] is None

    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/entities/ent_1'
    assert rec.calls[1]['params'] == {'expand[]': ['connect', 'credit_score']}


def test_files_retrieve_and_download_bytes():
    m = Method(env='dev', api_key='sk_test')
    pdf_bytes = b'%PDF-1.4\n%fake error bytes\n%%EOF'
    file_doc = {
        'id': 'file_123',
        'type': 'credit_report_pdf',
        'mime_type': 'application/pdf',
        'download_url': 'https://s3.example.com/file_123.pdf',
        'download_expires_at': '2026-03-30T01:00:00Z',
        'created_at': '2026-03-30T00:00:00Z',
        'updated_at': '2026-03-30T00:00:00Z',
    }
    responses = [
        make_response({'success': True, 'data': file_doc, 'message': None}),
        make_response(raw_bytes=pdf_bytes),
    ]
    with RequestRecorder(responses) as rec:
        meta = m.files.retrieve('file_123')
        content = m.files.download('file_123')

    assert rec.calls[0]['method'] == 'GET'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/files/file_123'
    assert meta['id'] == 'file_123'
    assert meta.mime_type == 'application/pdf'

    assert rec.calls[1]['method'] == 'GET'
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/files/file_123/download'
    assert content == pdf_bytes
    assert isinstance(content, bytes)


def test_intents_create():
    m = Method(env='dev', api_key='sk_test')
    intent_doc = {'id': 'int_evt_1', 'event': 'lending.application_started', 'context': {}, 'metadata': None}
    with RequestRecorder([make_response({'success': True, 'data': intent_doc, 'message': None})]) as rec:
        res = m.intents.create({
            'event': 'lending.application_started',
            'identity': {'entity_id': 'ent_1'},
            'context': {'source': 'app'},
        })

    assert rec.calls[0]['method'] == 'POST'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/intents'
    assert rec.calls[0]['data']['event'] == 'lending.application_started'
    assert res['id'] == 'int_evt_1'


def test_account_preauth_create_and_retrieve():
    m = Method(env='dev', api_key='sk_test')
    preauth_doc = {
        'id': 'preauth_1',
        'account_id': 'acc_1',
        'status': 'completed',
        'verified_ownership': 'match',
        'card_standing': 'active',
        'success_likelihood': 0.87,
        'optimal_retry_date': '2026-06-02',
    }
    responses = [
        make_response({'success': True, 'data': preauth_doc, 'message': None}),
        make_response({'success': True, 'data': preauth_doc, 'message': None}),
    ]
    with RequestRecorder(responses) as rec:
        created = m.accounts('acc_1').preauth.create({'purchase': {'amount': 9999, 'mcc': '4511'}})
        fetched = m.accounts('acc_1').preauth.retrieve('preauth_1')

    assert rec.calls[0]['method'] == 'POST'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/accounts/acc_1/preauth'
    assert rec.calls[0]['data'] == {'purchase': {'amount': 9999, 'mcc': '4511'}}
    assert created['success_likelihood'] == 0.87

    assert rec.calls[1]['method'] == 'GET'
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/accounts/acc_1/preauth/preauth_1'
    assert fetched['id'] == 'preauth_1'


def test_report_schedules_crud_and_empty_delete_response():
    m = Method(env='dev', api_key='sk_test')
    schedule = {
        'id': 'rpt_sch_1',
        'type': 'payments.created.previous_day',
        'email_recipients': ['reports@example.com'],
        'status': 'active',
    }
    responses = [
        make_response({'success': True, 'data': schedule, 'message': None}),
        make_response({'success': True, 'data': [schedule], 'message': None}),
        make_response({'success': True, 'data': schedule, 'message': None}),
        make_response({'success': True, 'data': {**schedule, 'email_recipients': ['ops@example.com']}, 'message': None}),
        make_response(status_code=204),
    ]
    with RequestRecorder(responses) as rec:
        created = m.report_schedules.create({'type': 'payments.created.previous_day', 'email_recipients': ['reports@example.com']})
        listed = m.report_schedules.list()
        retrieved = m.report_schedules.retrieve('rpt_sch_1')
        updated = m.report_schedules.update('rpt_sch_1', {'email_recipients': ['ops@example.com']})
        deleted = m.report_schedules.delete('rpt_sch_1')

    assert [c['method'] for c in rec.calls] == ['POST', 'GET', 'GET', 'PUT', 'DELETE']
    assert [c['url'] for c in rec.calls] == [
        'https://dev.methodfi.com/report_schedules',
        'https://dev.methodfi.com/report_schedules',
        'https://dev.methodfi.com/report_schedules/rpt_sch_1',
        'https://dev.methodfi.com/report_schedules/rpt_sch_1',
        'https://dev.methodfi.com/report_schedules/rpt_sch_1',
    ]
    assert created['id'] == 'rpt_sch_1'
    assert len(listed) == 1
    assert retrieved['id'] == 'rpt_sch_1'
    assert updated['email_recipients'] == ['ops@example.com']
    assert deleted.to_dict() is None


def test_reports_list_and_download_text():
    m = Method(env='dev', api_key='sk_test')
    responses = [
        make_response({'success': True, 'data': [{'id': 'rpt_1'}], 'message': None}),
        make_response(text='id,status,error\npmt_1,failed,none\n'),
    ]
    with RequestRecorder(responses) as rec:
        listed = m.reports.list({'from_date': '2026-03-01', 'to_date': '2026-03-30'})
        csv_text = m.reports.download('rpt_1')

    assert rec.calls[0]['method'] == 'GET'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/reports'
    assert rec.calls[0]['params'] == {'from_date': '2026-03-01', 'to_date': '2026-03-30'}
    assert listed[0]['id'] == 'rpt_1'

    assert rec.calls[1]['method'] == 'GET'
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/reports/rpt_1/download'
    assert 'error' in csv_text


def test_opal_token_sessions_and_events():
    m = Method(env='dev', api_key='sk_secret')
    responses = [
        make_response({'success': True, 'data': {'token': 'otkn_123', 'session_id': 'osess_1', 'valid_until': '2026-03-31T00:00:00Z'}}),
        make_response({'success': True, 'data': {'id': 'osess_1', 'mode': 'balance_transfer'}}),
        make_response({'success': True, 'data': None}),
        make_response({'success': True, 'data': [{'type': 'balance_transfer.flow.started', 'mode': 'balance_transfer'}]}),
        make_response({'success': True, 'data': {'id': 'osess_1', 'mode': 'balance_transfer'}}),
        make_response({'success': True, 'data': {'id': 'osess_1', 'bt': {'payout_status': 'released'}}}),
        make_response({'success': True, 'data': {'id': 'osess_1', 'bt': {'payout_status': 'released'}}}),
    ]
    with RequestRecorder(responses) as rec:
        tok = m.opal.token.create({
            'entity_id': 'ent_1',
            'mode': 'balance_transfer',
            'balance_transfer': {'loan_amount': 1000000},
        })
        from_token = m.opal.token.retrieve('otkn_123')
        deactivated = m.opal.token.deactivate('otkn_123')
        events = m.opal.events.list('otkn_123')
        session = m.opal.sessions.retrieve('osess_1')
        released_with_source = m.opal.sessions.release_payments('osess_1', {'source': 'acc_src'})
        released_default = m.opal.sessions.release_payments('osess_1')

    assert tok['token'] == 'otkn_123'
    assert rec.calls[0]['method'] == 'POST'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/opal/token'
    assert rec.calls[0]['headers']['Authorization'] == 'Bearer sk_secret'

    assert from_token['id'] == 'osess_1'
    assert rec.calls[1]['method'] == 'GET'
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/opal/token'
    assert rec.calls[1]['headers']['Authorization'] == 'Bearer otkn_123'

    assert deactivated.to_dict() is None
    assert rec.calls[2]['method'] == 'DELETE'
    assert rec.calls[2]['url'] == 'https://dev.methodfi.com/opal/token'
    assert rec.calls[2]['headers']['Authorization'] == 'Bearer otkn_123'

    assert events[0]['type'] == 'balance_transfer.flow.started'
    assert rec.calls[3]['method'] == 'GET'
    assert rec.calls[3]['url'] == 'https://dev.methodfi.com/opal/events'
    assert rec.calls[3]['headers']['Authorization'] == 'Bearer otkn_123'

    assert session['id'] == 'osess_1'
    assert rec.calls[4]['method'] == 'GET'
    assert rec.calls[4]['url'] == 'https://dev.methodfi.com/opal/sessions/osess_1'
    assert rec.calls[4]['headers']['Authorization'] == 'Bearer sk_secret'

    assert released_with_source['bt']['payout_status'] == 'released'
    assert rec.calls[5]['method'] == 'POST'
    assert rec.calls[5]['url'] == 'https://dev.methodfi.com/opal/sessions/osess_1'
    assert rec.calls[5]['data'] == {'action': 'release_payments', 'data': {'source': 'acc_src'}}

    assert released_default['bt']['payout_status'] == 'released'
    assert rec.calls[6]['data'] == {'action': 'release_payments'}


def test_account_payment_instruments_update_and_delete():
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.accounts('acc_1').payment_instruments.update(
            'pmt_inst_1',
            {'inbound_achwire_payment': {'reversal_account': 'acc_rev_1'}},
            request_opts={'idempotency_key': 'idem_pi_upd'},
        )
        m.accounts('acc_1').payment_instruments.delete(
            'pmt_inst_1',
            request_opts={'idempotency_key': 'idem_pi_del'},
        )

    assert rec.calls[0]['method'] == 'PUT'
    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/accounts/acc_1/payment_instruments/pmt_inst_1'
    assert rec.calls[0]['data'] == {'inbound_achwire_payment': {'reversal_account': 'acc_rev_1'}}
    assert rec.calls[0]['headers']['Idempotency-Key'] == 'idem_pi_upd'

    assert rec.calls[1]['method'] == 'DELETE'
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/accounts/acc_1/payment_instruments/pmt_inst_1'
    assert rec.calls[1]['headers']['Idempotency-Key'] == 'idem_pi_del'


def test_consolidated_resources_routing():
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.secrets.list()
        m.forwarding_requests.retrieve('fwd_1')
        m.teams.mle.public_keys.list()
        m.managed_accounts.retrieve('macc_1')
        m.managed_accounts('macc_1').transactions.list()
        m.entities('ent_1').manual_connect.retrieve('mcxn_1')
        m.simulate.accounts('acc_1').verification_sessions('avf_1').amounts()
        m.simulate.payments.payment_instruments('pmt_inst_1').create({'amount': 100})

    expected = [
        ('GET', 'https://dev.methodfi.com/secrets'),
        ('GET', 'https://dev.methodfi.com/forwarding_requests/fwd_1'),
        ('GET', 'https://dev.methodfi.com/teams/mle/public_keys'),
        ('GET', 'https://dev.methodfi.com/managed_accounts/macc_1'),
        ('GET', 'https://dev.methodfi.com/managed_accounts/macc_1/transactions'),
        ('GET', 'https://dev.methodfi.com/entities/ent_1/manual_connect/mcxn_1'),
        ('GET', 'https://dev.methodfi.com/simulate/accounts/acc_1/verification_sessions/avf_1/amounts'),
        ('POST', 'https://dev.methodfi.com/simulate/payments/payment_instruments/pmt_inst_1'),
    ]
    assert [(c['method'], c['url']) for c in rec.calls] == expected


def test_typing_and_enum_updates():
    assert OpalTransactionsCreateOpts.__annotations__['transactions'] == typing.Dict[str, typing.Any]
    assert 'balance_transfer' in typing.get_args(OpalModesLiterals)
    assert 'student_loans' in typing.get_args(AccountFiltersAccountTypesLiterals)
    assert 'student_loan' in typing.get_args(AccountFiltersAccountTypesLiterals)
    assert 'partial_reversal_processing' in typing.get_args(PaymentStatusesLiterals)
    assert 'partially_reversed' in typing.get_args(PaymentStatusesLiterals)
    webhook_types = set(typing.get_args(WebhookTypesLiterals))
    assert {'entity_attribute.create', 'account_attribute.create', 'payment_instrument.update', 'method_jwk.create'} <= webhook_types


def test_error_handling_and_last_response_metadata():
    m = Method(env='dev', api_key='sk_test')
    headers = {
        'idem-request-id': 'req_abc',
        'idem-status': 'created',
        'pagination-page': '1',
        'pagination-page-count': '3',
        'pagination-page-limit': '10',
        'pagination-total-count': '25',
        'pagination-page-cursor-next': 'next_1',
    }
    responses = [
        make_response({'success': True, 'data': [{'id': 'ent_1'}], 'message': None}, headers=headers, method='GET', path_url='/entities'),
        make_response({'success': False, 'data': {'error': {'type': 'INVALID_REQUEST', 'sub_type': 'BAD_PARAM', 'code': 10001, 'message': 'bad'}}}, status_code=400),
        make_response({'success': False, 'data': {'error': {'type': 'INVALID_AUTHORIZATION', 'sub_type': 'UNAUTHORIZED', 'code': 10002, 'message': 'unauth'}}}, status_code=401),
        make_response({'success': False, 'data': {'error': {'type': 'API_ERROR', 'sub_type': 'INTERNAL', 'code': 10003, 'message': 'boom'}}}, status_code=500),
    ]
    with RequestRecorder(responses):
        res = m.entities.list()
        assert isinstance(res, MethodResponse)
        assert res.last_response.request_id == 'req_abc'
        assert res.last_response.idempotency_status == 'created'
        assert res.last_response.pagination['next_page'] == 'next_1'
        assert res.last_response.status == 200

        with pytest.raises(MethodInvalidRequestError):
            m.entities.retrieve('ent_bad')

        with pytest.raises(MethodAuthorizationError):
            m.entities.retrieve('ent_unauth')

        with pytest.raises(MethodInternalError):
            m.entities.retrieve('ent_err')


def test_http_errors_on_downloads_empty_bodies_and_html_pages():
    m = Method(env='dev', api_key='sk_test')
    err_404 = {'success': False, 'data': {'error': {'type': 'INVALID_REQUEST', 'sub_type': 'NOT_FOUND', 'code': 404, 'message': 'File not found'}}}
    err_401 = {'success': False, 'data': {'error': {'type': 'INVALID_AUTHORIZATION', 'sub_type': 'UNAUTHORIZED', 'code': 401, 'message': 'Unauthorized'}}}
    responses = [
        make_response(err_404, status_code=404),
        make_response(err_404, status_code=404),
        make_response(err_401, status_code=401),
        make_response(status_code=500, reason='Internal Server Error'),
        make_response(status_code=401, reason='Unauthorized'),
        make_response(text='<html><body>502 Bad Gateway</body></html>', status_code=502, reason='Bad Gateway'),
    ]
    with RequestRecorder(responses):
        with pytest.raises(MethodInvalidRequestError) as file_404:
            m.files.download('file_missing')
        assert file_404.value.sub_type == 'NOT_FOUND'

        with pytest.raises(MethodInvalidRequestError) as report_404:
            m.reports.download('rpt_missing')
        assert report_404.value.sub_type == 'NOT_FOUND'

        with pytest.raises(MethodAuthorizationError):
            m.files.download('file_unauth')

        with pytest.raises(MethodInternalError) as empty_500:
            m.entities.retrieve('ent_500')
        assert empty_500.value.sub_type == 'HTTP_500'
        assert empty_500.value.code == 500

        with pytest.raises(MethodAuthorizationError) as empty_401:
            m.entities.retrieve('ent_401')
        assert empty_401.value.sub_type == 'HTTP_401'

        with pytest.raises(MethodInternalError) as html_502:
            m.entities.retrieve('ent_502')
        assert html_502.value.sub_type == 'HTTP_502'
        assert '502 Bad Gateway' in html_502.value.message


def test_method_error_subclasses_exception():
    assert issubclass(MethodError, Exception)
    assert issubclass(MethodInvalidRequestError, Exception)
    assert issubclass(MethodAuthorizationError, Exception)
    assert issubclass(MethodInternalError, Exception)
    err = MethodInvalidRequestError({'type': 'INVALID_REQUEST', 'sub_type': 'BAD', 'code': '1', 'message': 'invalid input'})
    assert isinstance(err, Exception)
    assert str(err) == 'invalid input'


def test_path_segment_encoding_and_traversal_protection():
    from method.resources.Accounts.Attributes import AccountAttributesCreateOpts
    from method.resources.Entities.Attributes import EntityAttributesCreateOpts

    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.entities.retrieve('ent 1?x=y#z')
        m.entities.retrieve('ent_1/connect')
        m.entities.retrieve('ent_1/../../teams')
        m.entities('ent_1/connect').attributes.create()
        m.entities.withdraw_consent('ent_1/evil')
        m.elements.token.results('pk_elem_1/extra')

    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/entities/ent%201%3Fx%3Dy%23z'
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/entities/ent_1%2Fconnect'
    assert rec.calls[2]['url'] == 'https://dev.methodfi.com/entities/ent_1%2F..%2F..%2Fteams'
    assert rec.calls[3]['url'] == 'https://dev.methodfi.com/entities/ent_1%2Fconnect/attributes'
    assert rec.calls[4]['url'] == 'https://dev.methodfi.com/entities/ent_1%2Fevil/consent'
    assert rec.calls[5]['url'] == 'https://dev.methodfi.com/elements/token/pk_elem_1%2Fextra/results'

    for bad in ('', '.', '..'):
        with pytest.raises(ValueError, match='Invalid path segment'):
            m.entities.retrieve(bad)
        with pytest.raises(ValueError, match='Invalid path segment'):
            m.entities(bad)

    assert EntityAttributesCreateOpts.__total__ is False
    assert AccountAttributesCreateOpts.__total__ is False


def test_httpclient_dunder_and_private_attr_guard():
    import copy

    client = HttpClient('https://dev.methodfi.com/entities')
    assert not hasattr(client, '__deepcopy__')
    assert not hasattr(client, '__copy__')
    assert not hasattr(client, '__setstate__')
    assert not hasattr(client, '_nonexistent')
    with pytest.raises(AttributeError):
        getattr(client, '__deepcopy__')
    with pytest.raises(AttributeError):
        getattr(client, '__copy__')
    with pytest.raises(AttributeError):
        getattr(client, '_private')
    copied = copy.deepcopy(client)
    assert isinstance(copied, HttpClient)
    assert copied.url == 'https://dev.methodfi.com/entities'


def test_request_timeout_default_and_override():
    m_default = Method(env='dev', api_key='sk_test')
    m_custom = Method(env='dev', api_key='sk_test', timeout=12.5)
    m_tuple = Method(env='dev', api_key='sk_test', timeout=(3.0, 15.0))
    m_none = Method(env='dev', api_key='sk_test', timeout=None)

    with RequestRecorder() as rec:
        m_default.ping()
        m_custom.ping()
        m_tuple.ping()
        m_none.ping()

    assert DEFAULT_TIMEOUT == 80.0
    assert rec.calls[0]['timeout'] == 80.0
    assert rec.calls[1]['timeout'] == 12.5
    assert rec.calls[2]['timeout'] == (3.0, 15.0)
    assert rec.calls[3]['timeout'] is None


def test_verification_sessions_and_identities_zero_arg_create():
    m = Method(env='dev', api_key='sk_test')
    with RequestRecorder() as rec:
        m.entities('ent_1').verification_sessions.create()
        m.entities('ent_1').identities.create()

    assert rec.calls[0]['url'] == 'https://dev.methodfi.com/entities/ent_1/verification_sessions'
    assert rec.calls[0]['data'] == {}
    assert rec.calls[1]['url'] == 'https://dev.methodfi.com/entities/ent_1/identities'
    assert rec.calls[1]['data'] == {}
