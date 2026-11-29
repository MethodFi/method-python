from typing import List, Literal, Optional, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, RequestOpts, Resource, ResourceListOpts


ReportScheduleTypesLiterals = Literal[
    'ach.pull.nightly',
    'ach.reversals.nightly',
    'entities.created.previous_day',
    'payments.created.previous_day',
    'payments.failed.previous_day',
    'reversals.pull_funded.previous_day',
    'reversals.push_funded.previous_day',
]


ReportScheduleStatusesLiterals = Literal[
    'active',
    'inactive',
]


class ReportSchedule(TypedDict):
    id: str
    type: ReportScheduleTypesLiterals
    email_recipients: List[str]
    status: ReportScheduleStatusesLiterals
    created_at: str
    updated_at: str


class ReportScheduleCreateOpts(TypedDict, total=False):
    type: ReportScheduleTypesLiterals
    email_recipients: Optional[List[str]]


class ReportScheduleUpdateOpts(TypedDict):
    email_recipients: Optional[List[str]]


class ReportScheduleResource(Resource):
    def __init__(self, config: Configuration):
        super(ReportScheduleResource, self).__init__(config.add_path('report_schedules'))

    def retrieve(self, _id: str) -> MethodResponse[ReportSchedule]:
        return super(ReportScheduleResource, self)._get_with_id(_id)

    def list(self, params: Optional[ResourceListOpts] = None) -> MethodResponse[List[ReportSchedule]]:
        return super(ReportScheduleResource, self)._list(params)

    def create(self, opts: ReportScheduleCreateOpts, request_opts: Optional[RequestOpts] = None) -> MethodResponse[ReportSchedule]:
        return super(ReportScheduleResource, self)._create(opts, request_opts=request_opts)

    def update(self, _id: str, opts: ReportScheduleUpdateOpts, request_opts: Optional[RequestOpts] = None) -> MethodResponse[ReportSchedule]:
        return super(ReportScheduleResource, self)._update_with_id(_id, opts, request_opts=request_opts)

    def delete(self, _id: str, request_opts: Optional[RequestOpts] = None) -> MethodResponse[Optional[ReportSchedule]]:
        return super(ReportScheduleResource, self)._delete(_id, request_opts=request_opts)
