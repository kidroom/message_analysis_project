from models.push_model import Push_Model
import jieba
import numpy as np
import pandas as pd
import lightgbm as lgb
import joblib
from datetime import datetime, timedelta
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, log_loss, accuracy_score, mean_squared_error
from lib.mysql_dbcontext import DbContext
from lib.datetime_extension import get_date_range
from lib.log import log
from lib.config import config

push_model_file_name = "push_prediction_model.txt"
push_vectorizer_file_name = "push_tfidf_vectorizer.pkl"


def jieba_tokenizer(text):
    """斷詞(中文)"""
    return list(jieba.cut(text))


def push_demo_data():
    """點擊率分析demo資料"""
    df = pd.DataFrame(
        {
            "title": [
                "限時優惠！快來搶購",
                "你收到一封新訊息",
                "本週熱銷排行榜出爐",
                "別錯過！最後一天特價",
                "最新通知",
                "fwqefesdsafewqtggdsaaewqw",
                "eeeeeeeeeeeeeeee",
                "test message",
                "新品上架",
                "廣告通知",
            ],
            "clicked": [1, 0, 1, 1, 1, 1, 0, 1, 1, 0],
        }
    )

    return df["title"], df["clicked"]


def get_push_data():
    """取得後臺推播資料"""
    # 建立 DbContext 物件
    db_context = DbContext()
    # 連線到資料庫
    db_context.connect()

    # 將時間格式化為 SQL 可接受的字串
    day_type = config("PUSH_DATE_TYPE")
    day_size = config("PUSH_DATE_RANGE", cast=int)
    (start_time, end_time) = get_date_range(day_type, day_size)

    if db_context.connection:
        query = "select pdr.id, pe.contents, pdr.is_read from push_device_record pdr join push_event pe on pdr.push_event_id = pe.id where pdr.create_date >= %s and pdr.create_date <= %s"
        data = db_context.execute_query(query, (start_time, end_time))
        result = [Push_Model(*row) for row in data]

        db_context.close()

        return result


def get_push_lightGBM(push_data):
    """lightGBM分析
    使用二分法分析
    Args:
        push_data(model): 推播歷史資料
    """
    analysis_data = [article.contents for article in push_data]
    target = [article.is_read for article in push_data]

    # 2. TF-IDF 向量化
    tfidf = TfidfVectorizer(tokenizer=jieba_tokenizer)
    X = tfidf.fit_transform(analysis_data)
    joblib.dump(tfidf, push_vectorizer_file_name)

    # 3. 目標欄位
    y = target

    # 4. 資料切分
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # 5. LightGBM 訓練
    train_data = lgb.Dataset(X_train, label=y_train)
    test_data = lgb.Dataset(X_test, label=y_test)

    params = {"objective": "binary", "metric": "auc", "verbose": -1}

    callbacks = [lgb.callback.early_stopping(stopping_rounds=10)]
    model = lgb.train(params, train_data, valid_sets=[test_data], callbacks=callbacks)

    model.save_model(push_model_file_name)


def get_push_lightGBM_test(push_data):

    analysis_data = [article.contents for article in push_data]
    target = [article.is_read for article in push_data]

    # TF-IDF 向量化
    tfidf = TfidfVectorizer(tokenizer=jieba_tokenizer)
    X = tfidf.fit_transform(analysis_data)
    joblib.dump(tfidf, push_vectorizer_file_name)

    # 目標欄位
    y = target

    # 資料切分
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # LightGBM 訓練
    train_data = lgb.Dataset(X_train, y_train)
    test_data = lgb.Dataset(X_test, y_test)

    # 設定模型參數
    params = {
        "objective": "binary",  # 二元分類任務
        "metric": ["auc"],  # 評估指標：AUC 和 LogLoss
        "boosting_type": "gbdt",
        "num_leaves": 31,
        "learning_rate": 0.05,
        "feature_fraction": 0.9,
        "bagging_fraction": 0.8,
        "bagging_freq": 5,
        "verbose": -1,
        "random_state": 42,
        "n_estimators": 100,  # 可以先設定一個較小的迭代次數，後續再調整
    }

    # 使用回調函數實現早停
    callbacks = [lgb.callback.early_stopping(stopping_rounds=10)]
    model = lgb.train(params, train_data, valid_sets=[test_data], callbacks=callbacks)
    # 保存和載入模型
    model.save_model(push_model_file_name)

    # 預測
    y_pred_proba = model.predict(X_test, num_iteration=model.best_iteration)
    log.debug(f"AUC:{roc_auc_score(y_test, y_pred_proba )}")

    # 可以將機率轉換為二元預測 (點擊或未點擊)，設定一個閾值 (例如 0.5)
    threshold = 0.5
    y_pred = np.where(y_pred_proba > threshold, 1, 0)

    # 評估模型
    auc = roc_auc_score(y_test, y_pred_proba)
    logloss = log_loss(y_test, y_pred_proba)
    accuracy = accuracy_score(y_test, y_pred)
    log.debug(f"auc: {auc:.4f}\n logloss: {logloss:.4f}\n accuracy: {accuracy:.4f}")

    # 預測新推播
    new_title = ["你收到一封新訊息"]
    X_new = tfidf.transform(new_title)
    click_prob = model.predict(X_new)[0]
    log.debug(f"預測點擊機率: {click_prob}")


def get_analysis_push_data():
    """取得後臺要推播的資料
    Returns:
        result(array):後臺要推播的資料
    """
    db_context = DbContext()  # 建立 DbContext 物件
    db_context.connect()  # 連線到資料庫

    now = datetime.now()  # 將時間格式化為 SQL 可接受的字串
    end_date = now.date() + timedelta(hours=now.hour, minutes=now.minute)

    if db_context.connection:
        query = "select * from push_event pe where (status =1 or status = 4) and push_status not 1 and push_date <= %s order by push_date "
        data = db_context.execute_query(query, (end_date))
        if data is None or not data:
            return None
        log.debug(f"data: {data}")
        result = [Push_Model(*row) for row in data]
        log.debug(f"push data len: {len(result)}")

        db_context.close()

        return result


def analysis_data(push_data):
    """分析後台推播訊息
    Args:
        push_data(model):後臺推播資料
    Returns:
        click_prob(array):點擊率陣列
    """
    bst = lgb.Booster(model_file=push_model_file_name)

    # TF-IDF 向量化
    tfidf = joblib.load(push_vectorizer_file_name)
    # click_probs = []
    X_new = tfidf.transform(push_data)
    click_probs = bst.predict(X_new)
    # for word in push_data:
    #     X_new = tfidf.transform(word)
    #     click_probs.append()

    return click_probs


def save_analysis_data(analysis_data):
    """儲存資料 TODO
    Args:
        analysis_data(model): 分析過的資料
    """


def push_create_analysis_model():
    push_data = get_push_data()
    if push_data is None or not push_data:
        log.warning(f"沒有push資料可以分析")
        return
    get_push_lightGBM_test(push_data)


def analysis_push_data():
    """分析後台推播資料"""
    if config("DEBUG", cast=bool):
        # 預測新推播
        push_data = [
            {"id": "1", "content": "新品上市大優惠，立即搶購！"},
            {"id": "2", "content": "春季折扣全館五折起"},
            {"id": "3", "content": "會員限定！超值點數回饋"},
            {"id": "4", "content": "飲料買一送一最後一天"},
            {
                "id": "5",
                "content": "喜您，本期發票已開獎完畢，您已中獎500元，請立即點擊查看！",
            },
            {
                "id": "6",
                "content": "Fami煮煮推播測試-到期-訂單查詢-2024/04/19-202404-14",
            },
            {"id": "7", "content": "test message"},
            {"id": "8", "content": "折扣"},
            {"id": "8", "content": "你收到一封新訊息"},
        ]
    else:
        push_data = get_analysis_push_data()
    if push_data is None or not push_data:
        log.warning(f"沒有push資料可以分析")
        return None
    log.debug(f"type: {type(push_data)}")
    contents = [article.get("content") for article in push_data]
    click_probs = analysis_data(contents)
    for model, click_prob in zip(push_data, click_probs):
        model["click_prob"] = click_prob

    log.debug(f"push_data: \n{push_data}")
    save_analysis_data(push_data)
