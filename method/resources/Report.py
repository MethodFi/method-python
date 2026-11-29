from typing import Any, Dict, List, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, RequestOpts, Resource, ResourceListOpts


ReportTypesLiterals = Literal[
    'payments.created.current',
    'payments.created.previous',
    'payments.updated.current',
    'payments.updated.previous',
    'payments.created.previous_day',
    'payments.failed.previous_day',
    'payments.outstanding_itemized.daily',
    'payments.outstanding_itemized.total',
    'payments.outstanding_itemized.pull_daily',
    'payments.outstanding_itemized.pull_total',
    'payments.outstanding_itemized.push_daily',
    'payments.outstanding_itemized.push_total',
    'payments.outstanding_summary.daily',
    'payments.outstanding_summary.total',
    'payments.outstanding_summary.pull_daily',
    'payments.outstanding_summary.pull_total',
    'payments.outstanding_summary.push_daily',
    'payments.outstanding_summary.push_total',
    'ach.pull.upcoming',
    'ach.pull.previous',
    'ach.pull.nightly',
    'ach.reversals.nightly',
    'reversals.pull_funded.previous_day',
    'reversals.push_funded.previous_day',
    'entities.created.previous_day',
    'reserve_fbo_balance.created.previous_day',
    'team_fbo_balance.created.previous_day',
    'team_fbo_bai2.created.previous_day',
]


ReportRetrieveTypesLiterals = Literal[
    ReportTypesLiterals,
    'ach.debit.daily',
]


ReportStatusesLiterals = Literal[
    'processing',
    'completed',
]


class Report(TypedDict):
    id: str
    type: ReportRetrieveTypesLiterals
    url: str
    status: ReportStatusesLiterals
    metadata: Optional[Dict[str, Any]]
    created_at: str
    updated_at: str


class ReportCreateOpts(TypedDict, total=False):
    type: ReportTypesLiterals
    metadata: Optional[Dict[str, Any]]


class ReportResource(Resource):
    def __init__(self, config: Configuration):
        super(ReportResource, self).__init__(config.add_path('reports'))

    def retrieve(self, _id: str) -> MethodResponse[Report]:
        return super(ReportResource, self)._get_with_id(_id)

    def list(self, params: Optional[ResourceListOpts] = None) -> MethodResponse[List[Report]]:
        return super(ReportResource, self)._list(params)

    def create(self, opts: ReportCreateOpts, request_opts: Optional[RequestOpts] = None) -> MethodResponse[Report]:
        return super(ReportResource, self)._create(opts, request_opts=request_opts)

    def download(self, _id: str) -> str:
        return super(ReportResource, self)._download(_id)
