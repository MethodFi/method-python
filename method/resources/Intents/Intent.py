from typing import Any, Dict, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, RequestOpts, Resource
from method.resources.Entities.Types import EntityAddress


IntentEventLiterals = Literal[
    'user.signed_up',
    'user.logged_in',
    'user.session_started',
    'user.onboarding_started',
    'user.onboarding_completed',
    'user.profile_updated',
    'pfm.app_opened',
    'pfm.dashboard_opened',
    'pfm.payoff_plan_started',
    'pfm.payoff_plan_completed',
    'lending.prequalification_started',
    'lending.prequalified',
    'lending.eligible_new',
    'lending.eligible_maintain',
    'lending.application_started',
    'lending.application_submitted',
    'lending.offer_sent',
    'lending.offer_viewed',
    'lending.offer_accepted',
    'commerce.item_added_to_cart',
    'commerce.checkout_started',
    'commerce.payment_step_opened',
    'commerce.payment_method_selected',
]


IntentContextSourceLiterals = Literal[
    'website',
    'app',
    'email',
    'chat',
]


class IntentContext(TypedDict, total=False):
    external_user_id: Optional[str]
    session_id: Optional[str]
    source: Optional[IntentContextSourceLiterals]
    client_ip_address: Optional[str]
    client_user_agent: Optional[str]


class IntentIdentityIndividual(TypedDict, total=False):
    first_name: str
    last_name: str
    phone: Optional[str]
    email: Optional[str]
    dob: Optional[str]
    address: Optional[EntityAddress]


class IntentIdentity(TypedDict, total=False):
    entity_id: Optional[str]
    individual: Optional[IntentIdentityIndividual]


class IntentCreateOpts(TypedDict, total=False):
    event: IntentEventLiterals
    identity: IntentIdentity
    context: Optional[IntentContext]
    metadata: Optional[Dict[str, Any]]


class Intent(TypedDict):
    id: str
    event: IntentEventLiterals
    context: IntentContext
    metadata: Optional[Dict[str, Any]]
    created_at: str
    updated_at: str


class IntentResource(Resource):
    def __init__(self, config: Configuration):
        super(IntentResource, self).__init__(config.add_path('intents'))

    def create(self, opts: IntentCreateOpts, request_opts: Optional[RequestOpts] = None) -> MethodResponse[Intent]:
        return super(IntentResource, self)._create(opts, request_opts=request_opts)
