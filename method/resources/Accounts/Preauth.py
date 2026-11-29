from typing import Any, Dict, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.errors import ResourceError
from method.resource import MethodResponse, RequestOpts, Resource


PreauthStatusesLiterals = Literal[
    'pending',
    'completed',
    'failed',
]


PreauthVerifiedOwnershipLiterals = Literal[
    'match',
]


PreauthCardStandingLiterals = Literal[
    'active',
    'closed',
]


class PreauthPurchase(TypedDict, total=False):
    amount: int
    mcc: Optional[str]
    ip_address: Optional[str]
    txn_time: Optional[str]


class PreauthCreateOpts(TypedDict, total=False):
    purchase: PreauthPurchase
    metadata: Optional[Dict[str, Any]]


class Preauth(TypedDict):
    id: str
    account_id: str
    status: PreauthStatusesLiterals
    verified_ownership: Optional[PreauthVerifiedOwnershipLiterals]
    card_standing: Optional[PreauthCardStandingLiterals]
    success_likelihood: Optional[float]
    optimal_retry_date: Optional[str]
    error: Optional[ResourceError]
    metadata: Optional[Dict[str, Any]]
    created_at: str
    updated_at: str


class AccountPreauthResource(Resource):
    def __init__(self, config: Configuration):
        super(AccountPreauthResource, self).__init__(config.add_path('preauth'))

    def create(self, opts: PreauthCreateOpts, request_opts: Optional[RequestOpts] = None) -> MethodResponse[Preauth]:
        return super(AccountPreauthResource, self)._create(opts, request_opts=request_opts)

    def retrieve(self, preauth_id: str) -> MethodResponse[Preauth]:
        return super(AccountPreauthResource, self)._get_with_id(preauth_id)
