from typing import Literal, TypedDict

from method.configuration import Configuration
from method.resource import MethodResponse, Resource


FileTypesLiterals = Literal[
    'raw_credit_report',
    'credit_report_pdf',
]


class File(TypedDict):
    id: str
    type: FileTypesLiterals
    mime_type: str
    download_url: str
    download_expires_at: str
    created_at: str
    updated_at: str


class FileResource(Resource):
    def __init__(self, config: Configuration):
        super(FileResource, self).__init__(config.add_path('files'))

    def retrieve(self, _id: str) -> MethodResponse[File]:
        return super(FileResource, self)._get_with_id(_id)

    def download(self, _id: str) -> bytes:
        return super(FileResource, self)._download_bytes(_id)
