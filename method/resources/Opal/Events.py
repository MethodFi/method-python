from typing import Any, Dict, List, Optional, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, Resource


class OpalEvent(TypedDict):
    type: str
    mode: str
    object: str
    action: str
    timestamp: str
    data: Optional[Dict[str, Any]]


class OpalEventsResource(Resource):
    def __init__(self, config: Configuration):
        super(OpalEventsResource, self).__init__(config.add_path('events'))

    def list(self, token: str) -> MethodResponse[List[OpalEvent]]:
        return super(OpalEventsResource, self)._list(headers={'Authorization': f'Bearer {token}'})
