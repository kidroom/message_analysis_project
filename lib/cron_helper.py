from apscheduler.triggers.cron import CronTrigger


def convert_cron_trigger(cron_str, timezone=None):
    """cron 表示式轉換成 CronTrigger"""
    values = cron_str.split()
    if len(values) < 6:
        raise ValueError(
            f"Wrong number of fields; got {len(values)}, expected at least 6"
        )

    return CronTrigger(
        second=values[0],
        minute=values[1],
        hour=values[2],
        day=values[3],
        month=values[4],
        day_of_week=values[5],
        year=values[6] if len(values) > 6 else None,
        timezone=timezone,
    )
