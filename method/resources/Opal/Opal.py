from method.configuration import Configuration
from method.resource import Resource
from method.resources.Opal.Events import OpalEventsResource
from method.resources.Opal.Sessions import OpalSessionsResource
from method.resources.Opal.Token import OpalTokenResource


class OpalResource(Resource):
    token: OpalTokenResource
    sessions: OpalSessionsResource
    events: OpalEventsResource

    def __init__(self, config: Configuration):
        _config = config.add_path('opal')
        super(OpalResource, self).__init__(_config)
        self.token = OpalTokenResource(_config)
        self.sessions = OpalSessionsResource(_config)
        self.events = OpalEventsResource(_config)
