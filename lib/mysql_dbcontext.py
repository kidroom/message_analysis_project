import mysql.connector
from lib.log import log
from lib.config import config


class DbContext:

    def __init__(self):
        """初始化 DbContext"""
        self.host = config("DB_HOST")
        self.user = config("DB_USER")
        self.password = config("DB_PASSWORD")
        self.database = config("DB_DATABASE")
        self.connection = None
        log.debug(self.host)
        log.debug(self.user)
        log.debug(self.password)
        log.debug(self.database)

    def connect(self):
        """連線到 MySQL 資料庫"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
            )
        except mysql.connector.Error as error:
            log.error(f"連線失敗：{error}")

    def execute_query(self, query, values=None):
        """執行 SQL 查詢。
        Args:
            query (str): 要執行的 SQL 查詢。
            values (tuple, optional): 查詢中需要使用的值。

        Returns:
            list: 查詢結果，執行失敗時返回 None。
        """

        if not self.connection:
            log.info("請先連線到資料庫！")
            return None

        try:
            with self.connection.cursor() as cursor:
                if values:
                    cursor.execute(query, values)
                else:
                    cursor.execute(query)

                queryResult = cursor.fetchall()  # 取得查詢結果

                return queryResult
        except Exception as error:
            log.exception(f"查詢執行失敗：{error}")
            return None

    def close(self):
        """關閉連線。"""
        if self.connection:
            self.connection.close()
            self.connection = None
