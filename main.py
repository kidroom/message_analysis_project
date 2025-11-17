from apscheduler.schedulers.background import BackgroundScheduler
from app.analysis_controller import run_app
from schedule.sftp_analysis_schedule import sftp_analysis
from schedule.push_analysis_schedule import push_analysis
from lib.config import config
from lib.cron_helper import convert_cron_trigger
import unittest

if __name__ == "__main__":
    # 建立排程器
    scheduler = BackgroundScheduler()
    # 新增排程任務
    # scheduler.add_job(sftp_analysis, "interval", minutes=1)
    # scheduler.add_job(push_analysis, "interval", minutes=1)
    # scheduler.add_job(sftp_analysis, convert_cron_trigger(config("SFTP_ANALYSIS_CRON")))
    # scheduler.add_job(push_analysis, convert_cron_trigger(config("PUSH_ANALYSIS_CRON")))
    # 啟動排程器
    scheduler.start()
    # 啟動 Flask 應用程式
    run_app()
