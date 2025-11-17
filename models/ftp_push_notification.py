from dataclasses import dataclass

import datetime


@dataclass
class Ftp_Push_Notification:
    id: int
    csv_id: int
    member_code: str
    contents: str
    sub_title: str
    inbox_title: str
    open_url: str
    event_type: int
    event_binding_other_id: int
    push_status: int
    show_start_date: datetime
    show_end_date: datetime
    campaign_id: str
    offer_id: str
    push_date: datetime
    is_read: str
    is_open: str
    click_from: int
    first_click_time: datetime
    msg_id: str
