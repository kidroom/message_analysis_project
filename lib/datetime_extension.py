import datetime
from lib.log import log
from lib.day_type import Day_Type


def get_date_range(day_type, day_size):
    """取得時間區間
    Args:
        day_type(str): 時間類型
        day_size(int): 時間範圍
    Returns:
        start_time: 開始時間
        end_time: 結束時間
    """
    now = datetime.datetime.now()
    start_time = now.strftime("%Y-%m-%d %H:%M:%S")
    end_time = now.strftime("%Y-%m-%d %H:%M:%S")

    if day_type.lower() == Day_Type.Days.name.lower():
        start_time = (now - datetime.timedelta(days=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    elif day_type.lower() == Day_Type.Seconds.name.lower():
        start_time = (now - datetime.timedelta(seconds=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    elif day_type.lower() == Day_Type.Microseconds.name.lower():
        start_time = (now - datetime.timedelta(microseconds=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    elif day_type.lower() == Day_Type.Milliseconds.name.lower():
        start_time = (now - datetime.timedelta(milliseconds=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    elif day_type.lower() == Day_Type.Minutes.name.lower():
        start_time = (now - datetime.timedelta(minutes=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    elif day_type.lower() == Day_Type.Hours.name.lower():
        start_time = (now - datetime.timedelta(hours=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    elif day_type.lower() == Day_Type.Weeks.name.lower():
        start_time = (now - datetime.timedelta(weeks=day_size)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    else:
        start_time = end_time

    log.debug(f"start_time:{start_time} end_time:{end_time}")

    return (start_time, end_time)
