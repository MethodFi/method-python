from typing import Any, Dict, List, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, Resource


OpalModesLiterals = Literal[
    'identity_verification',
    'connect',
    'card_connect',
    'account_verification',
    'transactions',
    'balance_transfer',
    'oauth',
]


OpalAppearanceLiterals = Literal[
    'light',
    'dark',
    'system',
]


SkipPIILiterals = Literal[
    'name',
    'dob',
    'address',
    'ssn_4',
]


AccountFiltersAccountTypesLiterals = Literal[
    'credit_card',
    'auto_loan',
    'mortgage',
    'personal_loan',
    'student_loan',
    'student_loans',
]


SelectionTypeLiterals = Literal['single', 'multiple', 'all']


class OpalAccountFiltersInclude(TypedDict, total=False):
    account_types: List[AccountFiltersAccountTypesLiterals]


class OpalAccountFiltersExclude(TypedDict, total=False):
    account_types: List[AccountFiltersAccountTypesLiterals]
    mch_ids: List[str]
    unverified_account_numbers: bool


class ConnectAccountFilters(TypedDict, total=False):
    include: OpalAccountFiltersInclude
    exclude: OpalAccountFiltersExclude


class CardConnectAccountFiltersExclude(TypedDict, total=False):
    mch_ids: List[str]
    unverified_account_numbers: bool


class CardConnectAccountFilters(TypedDict, total=False):
    exclude: CardConnectAccountFiltersExclude


class OpalIdentityVerificationCreateOpts(TypedDict, total=False):
    skip_pii: List[SkipPIILiterals]


class OpalConnectCreateOpts(TypedDict, total=False):
    skip_pii: List[SkipPIILiterals]
    selection_type: SelectionTypeLiterals
    account_filters: ConnectAccountFilters


class OpalCardConnectCreateOpts(TypedDict, total=False):
    skip_pii: List[SkipPIILiterals]
    selection_type: SelectionTypeLiterals
    enable_reselection: bool
    max_selection_count: int
    account_filters: CardConnectAccountFilters


class OpalAccountVerificationCreateOpts(TypedDict, total=False):
    account_id: str
    intent: Literal['data', 'payments', 'transactions']


class OpalTransactionsCreateOpts(TypedDict, total=False):
    transactions: Dict[str, Any]


class OpalBalanceTransferCreateOpts(TypedDict, total=False):
    loan_amount: int
    minimum_payment: Optional[int]
    maximum_payment: Optional[int]
    residual_amount_max: Optional[int]
    account_filters: Optional[ConnectAccountFilters]
    skip_pii: Optional[List[SkipPIILiterals]]


class OpalOAuthCreateOpts(TypedDict, total=False):
    selection_type: SelectionTypeLiterals
    account_filters: ConnectAccountFilters


class OpalTokenCreateOpts(TypedDict, total=False):
    mode: OpalModesLiterals
    entity_id: str
    entity: Dict[str, Any]
    session_id: str
    appearance: OpalAppearanceLiterals
    identity_verification: Optional[OpalIdentityVerificationCreateOpts]
    connect: Optional[OpalConnectCreateOpts]
    card_connect: Optional[OpalCardConnectCreateOpts]
    account_verification: Optional[OpalAccountVerificationCreateOpts]
    transactions: Optional[OpalTransactionsCreateOpts]
    balance_transfer: Optional[OpalBalanceTransferCreateOpts]
    oauth: Optional[OpalOAuthCreateOpts]


class OpalToken(TypedDict):
    token: str
    valid_until: str
    session_id: str


class OpalTokenResource(Resource):
    def __init__(self, config: Configuration):
        super(OpalTokenResource, self).__init__(config.add_path('token'))

    def create(self, opts: OpalTokenCreateOpts) -> MethodResponse[OpalToken]:
        return super(OpalTokenResource, self)._create(opts)

    def retrieve(self, token: str) -> MethodResponse[Dict[str, Any]]:
        return super(OpalTokenResource, self)._get(headers={'Authorization': f'Bearer {token}'})

    def deactivate(self, token: str) -> MethodResponse[None]:
        return super(OpalTokenResource, self)._delete(headers={'Authorization': f'Bearer {token}'})
