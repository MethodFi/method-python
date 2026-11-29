from typing import List, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.errors import ResourceError
from method.resource import MethodResponse, RequestOpts, Resource, ResourceListOpts


AccountPaymentInstrumentTypesLiterals = Literal[
    'card',
    'network_token',
    'inbound_achwire_payment'
]


class AccountPaymentInstrumentCreateOpts(TypedDict):
    type: AccountPaymentInstrumentTypesLiterals


class AccountPaymentInstrumentInboundACHWireUpdateOpts(TypedDict):
    reversal_account: str


class AccountPaymentInstrumentUpdateOpts(TypedDict):
    inbound_achwire_payment: AccountPaymentInstrumentInboundACHWireUpdateOpts


class AccountPaymentInstrumentNetworkToken(TypedDict):
    token: str


class AccountPaymentInstrumentCard(TypedDict):
    number: str
    exp_month: int
    exp_year: int


class AccountPaymentInstrumentInboundACHWirePayment(TypedDict):
    account_number: str
    routing_number: str
    reversal_account: Optional[str]


AccountPaymentInstrumentStatusesLiterals = Literal[
    'completed',
    'in_progress',
    'pending',
    'failed',
    'closed'
]


class AccountPaymentInstrument(TypedDict):
    id: str
    account_id: str
    type: AccountPaymentInstrumentTypesLiterals
    network_token: Optional[AccountPaymentInstrumentNetworkToken]
    card: Optional[AccountPaymentInstrumentCard]
    inbound_achwire_payment: Optional[AccountPaymentInstrumentInboundACHWirePayment]
    chargeable: bool
    status: AccountPaymentInstrumentStatusesLiterals
    error: Optional[ResourceError]
    created_at: str
    updated_at: str


class AccountPaymentInstrumentsResource(Resource):
    def __init__(self, config: Configuration):
        super(AccountPaymentInstrumentsResource, self).__init__(config.add_path('payment_instruments'))

    def retrieve(self, pmt_inst_id: str) -> MethodResponse[AccountPaymentInstrument]:
        return super(AccountPaymentInstrumentsResource, self)._get_with_id(pmt_inst_id)

    def list(self, params: Optional[ResourceListOpts] = None) -> MethodResponse[List[AccountPaymentInstrument]]:
        return super(AccountPaymentInstrumentsResource, self)._list(params)

    def create(self, data: AccountPaymentInstrumentCreateOpts) -> MethodResponse[AccountPaymentInstrument]:
        return super(AccountPaymentInstrumentsResource, self)._create(data)

    def update(
        self,
        pmt_inst_id: str,
        data: AccountPaymentInstrumentUpdateOpts,
        request_opts: Optional[RequestOpts] = None,
    ) -> MethodResponse[AccountPaymentInstrument]:
        return super(AccountPaymentInstrumentsResource, self)._update_with_id(pmt_inst_id, data, request_opts=request_opts)

    # Supported only for payment instruments of type inbound_achwire_payment; returns the closed instrument.
    def delete(
        self,
        pmt_inst_id: str,
        request_opts: Optional[RequestOpts] = None,
    ) -> MethodResponse[AccountPaymentInstrument]:
        return super(AccountPaymentInstrumentsResource, self)._delete(pmt_inst_id, request_opts=request_opts)
