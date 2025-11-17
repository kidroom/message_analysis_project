import array
from dataclasses import dataclass
from typing import List
from decimal import Decimal


@dataclass
class Ftp_Group:
    seq: int
    contents: str
    inbox_title: str
    count: int


@dataclass
class Ftp_Category:
    category: array


@dataclass
class Ftp_Openai_Request:
    category: Ftp_Category
    data: List[Ftp_Group]


@dataclass
class Ftp_Openai_Response_Group:
    name: str
    ids: List[int]
    count: int
    rate: Decimal
    rate_str: str


@dataclass
class Ftp_Openai_Response:
    category: array
    group: List[Ftp_Openai_Response_Group]


@dataclass
class Ftp_Openai_Category_Response:
    category: array


@dataclass
class Ftp_Openai_Category_Response:
    category: array


@dataclass
class Ftp_Openai_Summary:
    name: str
    count: int
    rate: str
