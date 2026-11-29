from typing import Any, Dict, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, RequestOpts, Resource


OpalBalanceTransferPayoutStatusLiterals = Literal[
    'pending_amounts',
    'pending_release',
    'released',
]


class OpalSessionBalanceTransfer(TypedDict, total=False):
    loan_amount: int
    minimum_payment: int
    maximum_payment: int
    residual_amount_max: Optional[int]
    allocations: Dict[str, int]
    payout_status: OpalBalanceTransferPayoutStatusLiterals
    payment_ids: Dict[str, Optional[str]]
    released_at: Optional[str]
    completed: bool


class OpalSession(TypedDict, total=False):
    id: str
    config: Optional[Dict[str, Any]]
    entity: Optional[Dict[str, Any]]
    mode: str
    oauth: Optional[Dict[str, Any]]
    idv: Optional[Dict[str, Any]]
    cxn: Optional[Dict[str, Any]]
    avf: Optional[Dict[str, Any]]
    txn: Optional[Dict[str, Any]]
    bt: Optional[OpalSessionBalanceTransfer]
    completed_at: Optional[str]
    created_at: str
    updated_at: str


class OpalSessionReleasePaymentsOpts(TypedDict, total=False):
    source: Optional[str]


class OpalSessionsResource(Resource):
    def __init__(self, config: Configuration):
        super(OpalSessionsResource, self).__init__(config.add_path('sessions'))

    def retrieve(self, session_id: str) -> MethodResponse[OpalSession]:
        return super(OpalSessionsResource, self)._get_with_id(session_id)

    def release_payments(
        self,
        session_id: str,
        data: Optional[OpalSessionReleasePaymentsOpts] = None,
        request_opts: Optional[RequestOpts] = None,
    ) -> MethodResponse[OpalSession]:
        body: Dict[str, Any] = {'action': 'release_payments'}
        if data is not None:
            body['data'] = data
        return super(OpalSessionsResource, self)._post_with_id(session_id, body, request_opts=request_opts)
