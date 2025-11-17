import csv
from ctypes import cast
from dataclasses import asdict, fields
from decimal import Decimal
import io
import json
from lib.azure_openai import chat_with_azure_openai
from lib.config import config
from lib.datetime_extension import get_date_range
from lib.log import log
from lib.mysql_dbcontext import DbContext
from models.azure_openai_model import (
    Ftp_Openai_Request,
    Ftp_Group,
    Ftp_Openai_Response,
    Ftp_Openai_Response_Group,
    Ftp_Openai_Summary,
    Ftp_Openai_Category_Response,
)
from typing import List

batch_size = config("AZURE_OPENAI_SFTP_BATCH_SIZE", cast=int)


def category_response_format():
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "test",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "A list of categories.",
                    }
                },
                "required": ["category"],
                "additionalProperties": False,
            },
        },
    }


def get_sftp_group_data():
    db_context = DbContext()
    db_context.connect()

    # 將時間格式化為 SQL 可接受的字串
    day_type = config("SFTP_DATE_TYPE")
    day_size = config("SFTP_DATE_RANGE", cast=int)
    (start_time, end_time) = get_date_range(day_type, day_size)

    if db_context.connection:
        query = (
            "SELECT "
            "   @rownum := @rownum + 1 AS seq,"
            "   contents, "
            "   inbox_title, "
            "   count"
            " FROM ("
            "   SELECT contents, inbox_title, COUNT(1) AS count"
            "   FROM ftp_push_notification"
            "   WHERE push_date >= %s and push_date <= %s"
            "   GROUP BY contents, inbox_title"
            "   ORDER BY RAND()"
            # "   LIMIT 300"  # TODO 測試資料總量
            " ) AS subquery,"
            " (SELECT @rownum := 0) AS init"
        )
        data = db_context.execute_query(query, (start_time, end_time))
        result = [Ftp_Group(*row) for row in data]
        db_context.close()

        return result


def list_to_csv_string(data: List[Ftp_Group]) -> str:
    """Ftp_Group轉換成csv
    Args:
        data(list[Ftp_Group]): sftp 資料庫 group 群集
    Return:
        result(str): csv 文字串
    """
    output = io.StringIO()
    writer = csv.writer(output)

    # 寫入資料
    if data:
        headers = [f.name for f in fields(data[0])]
        writer.writerow(headers)

        for item in data:
            writer.writerow([getattr(item, f) for f in headers])

    return output.getvalue()


def count_digit(num: Decimal) -> int:
    """取得第一個不為0的小數位數"""
    if num == 0:
        return 0

    decimal_part = str(num).split(".")[1] if "." in str(num) else ""
    for i, ch in enumerate(decimal_part):
        if ch != "0":
            return i + 1
    return 0


def rate_str_display(data: list[Decimal]):
    """百分比format"""
    result = []
    max_precision = 0
    for value in data:
        precision = count_digit(value) - 2
        if max_precision < precision:
            max_precision = precision

    for value in data:
        if value == 0:
            result.append("0%")
            continue
        d = Decimal(f"{Decimal(str(value)) * Decimal("100"):.{max_precision}f}")
        formatted = format(d.normalize(), "f")
        result.append(f"{formatted}%")
    return result


def generate_categories(data: list[Ftp_Group]) -> list[str]:
    """產生分類 可能重複"""
    category_all: list[str] = []
    for i in range(0, len(data), batch_size):
        openai_model = Ftp_Openai_Request(
            category=[],
            data=data[i : i + batch_size],
        )
        json_str = json.dumps(
            asdict(openai_model), ensure_ascii=False, separators=(",", ":")
        )
        response = chat_with_azure_openai(
            api_key=config("AZURE_OPENAI_API_KEY"),
            endpoint=config("AZURE_OPENAI_ENDPOINT"),
            deployment=config("AZURE_OPENAI_DEPLOYMENT"),
            api_version=config("AZURE_OPENAI_API_VERSION"),
            response_format=category_response_format(),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是一個APP推播內容智能分類系統，專門為超商與會員生活APP進行推播內容的精準分類。您必須根據內容特徵、銷售策略和目標客群，提供精細化的分類標籤。"
                        "四項分類原則"
                        "1.命名規範要求"
                        "-必須包含修飾詞:每個分類都要有形容詞、副詞或限定詞"
                        "-禁止使用:會員優惠、商品推薦、活動通知等過於寬泛的詞彙"
                        "-禁止同一內容產生意義相同的多個分類"
                        "-必須與超商/會員APP相關的分類"
                        "2.銷售關鍵詞識別優先級"
                        "-第一優先級-促銷機制，例如:買一送一、第二件半價、滿額贈送、限時搶購"
                        "-第二優先級-會員權益，例如:會員專屬、會員通知"
                        "-第三優先級-商品特性，例如:新品上市、季節限定、聯名商品、預購商品"
                        "3.情境分類框架，依據時效性、目標客群、商品類別"
                        "-時效性，例如:今日限定、週末限時、月底優惠、節慶"
                        "-商品類別，例如:生鮮食品、早餐、午餐、晚餐、生活用品、飲品"
                        "4.分類信心度必須高，0~100分至少要高於85分"
                        "請基於以上框架，對傳入的APP推播內容進行精準分類分析，並且回覆內容要滿足下列條件:"
                        "- 結構必須是 {category:str[]}，category 是一維陣列"
                        "- 必須是精簡化的 JSON 格式"
                        "- 移除排版的空格和換行。"
                    ),
                },
                {
                    "role": "user",
                    "content": json_str,
                },
            ],
        )
        log.debug(f"批次分類:\n${response}")
        res_model = Ftp_Openai_Category_Response(**response)
        category_all.extend(res_model.category)

    log.debug(f"所有分類:\n${category_all}")
    return category_all


def organize_category(categories: list[str]):
    """整理分類"""
    category_all: list[str] = []
    openai_model = Ftp_Openai_Request(category=categories, data=[])
    json_str = json.dumps(
        asdict(openai_model), ensure_ascii=False, separators=(",", ":")
    )
    response = chat_with_azure_openai(
        api_key=config("AZURE_OPENAI_API_KEY"),
        endpoint=config("AZURE_OPENAI_ENDPOINT"),
        deployment=config("AZURE_OPENAI_DEPLOYMENT"),
        api_version=config("AZURE_OPENAI_API_VERSION"),
        messages=[
            {
                "role": "system",
                "content": (
                    "你是一個分類整合系統，根據傳入的分類進行整合，分類標準與條件如下:"
                    "- 相同與相似分類進行合併"
                    "回覆內容要滿足下列條件:"
                    "- 結構必須是 {category:str[]}，category 欄位包含所有分類的陣列"
                    "- 必須是精簡化的 JSON 格式"
                    "- 移除排版的空格和換行"
                ),
            },
            {
                "role": "user",
                "content": json_str,
            },
        ],
    )
    res_model = Ftp_Openai_Category_Response(**response)
    category_all.extend(res_model.category)

    return category_all


def sftp_openai():
    sftp_category = get_sftp_group_data()
    categories = generate_categories(sftp_category)
    categories = organize_category(categories)
    category_data: List[Ftp_Openai_Response_Group] = []
    total_summary_count = 0

    for i in range(0, len(sftp_category), batch_size):
        openai_model = Ftp_Openai_Request(
            category=categories,
            data=sftp_category[i : i + batch_size],
        )
        json_str = json.dumps(
            asdict(openai_model), ensure_ascii=False, separators=(",", ":")
        )
        log.debug(f"原始資料:\n${json_str}")
        response = chat_with_azure_openai(
            api_key=config("AZURE_OPENAI_API_KEY"),
            endpoint=config("AZURE_OPENAI_ENDPOINT"),
            deployment=config("AZURE_OPENAI_DEPLOYMENT"),
            api_version=config("AZURE_OPENAI_API_VERSION"),
            messages=[
                {
                    "role": "system",
                    "content": "你是一個資訊分類系統，會傳入分類與資訊，傳入分類是陣列格式，幫我把傳入的資訊分類。定義回傳資料的格式，結構必須是 {category:[str] 、group:[{ name:str, ids:[int] ,count:int }]}， category 欄位包含所有分類的陣列， group 欄位為分類資訊， name 為該群組分類名稱， ids 為分到該群組的 ID ， count 為所有歸屬到這個群組員資料的 count 總和。你的所有回覆都必須是精簡化的 JSON 格式，移除排版的空格和換行。",
                },
                {
                    "role": "user",
                    "content": json_str,
                },
            ],
        )

        res_model = Ftp_Openai_Response(**response)
        for group in res_model.group:
            total_count = sum(a.count for a in sftp_category if a.seq in group["ids"])
            result = next(
                (item for item in category_data if item["name"] == group["name"]), None
            )

            if result is None:
                result: Ftp_Openai_Response_Group = {}
                result["name"] = group["name"]
                result["ids"] = group["ids"]
                result["count"] = total_count
                category_data.append(result)
            else:
                result["ids"].extend(group["ids"])
                result["count"] = result["count"] + total_count

            total_summary_count = total_summary_count + total_count

    rates = []
    for item in category_data:
        item["rate"] = item["count"] / total_summary_count
        rates.append(item["rate"])

    rates_str = rate_str_display(rates)
    for item, rate_str in zip(category_data, rates_str):
        item["rate_str"] = rate_str

    summary_data = [
        Ftp_Openai_Summary(
            name=item["name"], count=item["count"], rate=item["rate_str"]
        )
        for item in category_data
    ]
    if category_data:
        log.debug(json.dumps(category_data, indent=2, ensure_ascii=False))
        log.debug(
            json.dumps([p.__dict__ for p in summary_data], indent=2, ensure_ascii=False)
        )
    return category_data
