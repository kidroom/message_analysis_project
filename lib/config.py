import os
from decouple import Config, RepositoryEnv
from pathlib import Path  # 建議使用 pathlib 處理路徑


class CustomConfig:
    def __init__(self):
        # 讀取環境變數 ENVIRONMENT（預設為 development）
        ENV = os.getenv("ENVIRONMENT", "uat")

        # 設定環境對應的 .env 路徑
        env_file = f".env.{ENV}"

        app_dir_path = Path(__file__).resolve().parent.parent
        file_path = app_dir_path / env_file

        self.config = Config(RepositoryEnv(file_path))

    def get_config(self) -> Config:
        return self.config


config = CustomConfig().get_config()
