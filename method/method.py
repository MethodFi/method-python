from typing import Optional

from method.configuration import Configuration, ConfigurationOpts
from method.resource import MethodResponse
from method.resources.Accounts import AccountResource
from method.resources.CardProduct import CardProductResource
from method.resources.Elements import ElementResource
from method.resources.Entities import EntityResource
from method.resources.Events import EventResource
from method.resources.Files import FileResource
from method.resources.ForwardingRequests import ForwardingRequestResource
from method.resources.HealthCheck import HealthCheckResource, PingResponse
from method.resources.Intents import IntentResource
from method.resources.ManagedAccounts import ManagedAccountResource
from method.resources.Merchant import MerchantResource
from method.resources.Opal import OpalResource
from method.resources.Payments import PaymentResource
from method.resources.Report import ReportResource
from method.resources.ReportSchedule import ReportScheduleResource
from method.resources.Secrets import SecretResource
from method.resources.Simulate import SimulateResource
from method.resources.Teams import TeamResource
from method.resources.Webhook import WebhookResource


class Method:
    accounts: AccountResource
    entities: EntityResource
    elements: ElementResource
    events: EventResource
    files: FileResource
    intents: IntentResource
    merchants: MerchantResource
    payments: PaymentResource
    reports: ReportResource
    report_schedules: ReportScheduleResource
    webhooks: WebhookResource
    healthcheck: HealthCheckResource
    simulate: SimulateResource
    card_products: CardProductResource
    opal: OpalResource
    secrets: SecretResource
    forwarding_requests: ForwardingRequestResource
    teams: TeamResource
    managed_accounts: ManagedAccountResource

    def __init__(self, opts: Optional[ConfigurationOpts] = None, **kwargs):
        _opts: ConfigurationOpts = {**(opts or {}), **kwargs}  # type: ignore
        config = Configuration(_opts)

        self.accounts = AccountResource(config)
        self.entities = EntityResource(config)
        self.elements = ElementResource(config)
        self.events = EventResource(config)
        self.files = FileResource(config)
        self.intents = IntentResource(config)
        self.merchants = MerchantResource(config)
        self.payments = PaymentResource(config)
        self.reports = ReportResource(config)
        self.report_schedules = ReportScheduleResource(config)
        self.webhooks = WebhookResource(config)
        self.healthcheck = HealthCheckResource(config)
        self.simulate = SimulateResource(config)
        self.card_products = CardProductResource(config)
        self.opal = OpalResource(config)
        self.secrets = SecretResource(config)
        self.forwarding_requests = ForwardingRequestResource(config)
        self.teams = TeamResource(config)
        self.managed_accounts = ManagedAccountResource(config)

    def ping(self) -> MethodResponse[PingResponse]:
        return self.healthcheck.retrieve()
