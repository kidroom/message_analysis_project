from importlib.resources import contents
from sys import api_version
from tkinter import FALSE
import jieba
import pandas as pd
import lightgbm as lgb
import joblib
from lib.mysql_dbcontext import DbContext
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import KBinsDiscretizer
from lib.config import config
from lib.log import log
from lib.datetime_extension import get_date_range
from models.ftp_push_notification import Ftp_Push_Notification
from collections import Counter


sftp_model_file_name = "sftp_prediction_model.txt"
sftp_vectorizer_file_name = "sftp_tfidf_vectorizer.pkl"


def jieba_tokenizer(text):
    """斷詞(中文)"""
    return list(jieba.cut(text))


def text_segment_test():
    """分詞測試"""

    texts = [
        # "易夢玲是誰？26歲「AI女神」憑美貌在外國時裝周爆紅，從校花女神變中國超人氣百萬網紅",
        "AI女神翻車了？李珠珢加盟韓職「掀退粉潮」 網揭「2致命缺點」嘆：來台賺錢沒想像中容易",
        # "多圖「AI女神」李珠珢來了！親揭加盟富邦2大關鍵初應援日期曝",
        "人間AI女神李珠珢「社群1舉動」台灣網友暴動喊：來定了！",
        # "自動化AI女神誇讚實在太厲害",
    ]

    # jieba.add_word("AI女神", freq=None, tag=None)
    # 1. 中文拆詞
    segmented_texts = [" ".join(jieba.cut_for_search(text)) for text in texts]

    # 2. 計算 TF-IDF
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(segmented_texts)
    vocab = vectorizer.get_feature_names_out()
    weights = tfidf_matrix.toarray().sum(axis=0)  # 計算每個詞彙的總權重

    # 顯示 TF-IDF 矩陣和詞彙
    log.debug("TF-IDF 矩陣：")
    log.debug(tfidf_matrix.toarray())
    log.debug("\n詞彙：")
    for word, weight in zip(vocab, weights):
        log.debug(f"{word}: {weight}")


def text_to_tfidf(texts):
    """將文字列表轉換成 TF-IDF 向量。
    Args:
        texts (list): 文字列表。

    Returns:
        tuple: TF-IDF 向量和詞彙列表。
    """

    # 1. 中文拆詞
    segmented_texts = [" ".join(jieba.cut(text)) for text in texts]

    # 2. 計算 TF-IDF
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(segmented_texts)
    vocab = vectorizer.get_feature_names_out()
    weights = tfidf_matrix.toarray().sum(axis=0)  # 計算每個詞彙的總權重

    return tfidf_matrix, vocab, weights


def show_segment_info(tfidf, X_tfidf):
    """顯示分詞資訊"""
    vocab = tfidf.get_feature_names_out()
    weights = X_tfidf.toarray().sum(axis=0)  # 計算每個詞彙的總權重

    log.debug("詞彙：")
    for word, weight in zip(vocab, weights):
        log.debug(f"{word}: {weight}")


def save_segment_file(tfidf, X_tfidf, file_count):
    """顯示分詞資訊"""
    vocab = tfidf.get_feature_names_out()
    weights = X_tfidf.toarray().sum(axis=0)  # 計算每個詞彙的總權重

    word_weights = sorted(zip(vocab, weights), key=lambda x: x[1], reverse=FALSE)

    day_type = config("SFTP_DATE_TYPE")
    day_size = config("SFTP_DATE_RANGE", cast=int)
    (start_time, end_time) = get_date_range(day_type, day_size)

    data1 = {
        "資料時間區間": [f"{start_time}~{end_time}"],
    }
    df1 = pd.DataFrame(data1)

    data2 = {
        "資料總數": [f"{file_count}"],
    }
    df2 = pd.DataFrame(data2)

    vocab_array = [word for word, weight in word_weights]
    weights_array = [weight for word, weight in word_weights]
    data3 = {"詞彙": vocab_array, "權重": weights_array}
    df3 = pd.DataFrame(data3)

    excel_filename = "sftp_summary.xlsx"
    with pd.ExcelWriter(excel_filename) as writer:
        df1.to_excel(writer, sheet_name="資料時間區間", index=False)
        df2.to_excel(writer, sheet_name="資料總數", index=False)
        df3.to_excel(writer, sheet_name="分詞權重", index=False)


def save_sftp_analysis_data(data):

    contents = [item.get("content") for item in data]
    rates = [item.get("rate") for item in data]
    similars = [item.get("similar") for item in data]
    model = {"訊息內容": contents, "權重": rates, "訊息種類": similars}
    df = pd.DataFrame(model).sort_values(by="權重", ascending=False)
    excel_filename = "sftp_summary.xlsx"
    with pd.ExcelWriter(excel_filename, engine="openpyxl", mode="a") as writer:
        df.to_excel(writer, sheet_name="訊息預測", index=False)


def text_analysis(models):
    """分析字串權重比"""

    contents = [model.contents for model in models]
    tfidf_matrix, vocab, weights = text_to_tfidf(contents)

    # 顯示 TF-IDF 矩陣和詞彙
    log.debug("TF-IDF 矩陣：")
    log.debug(tfidf_matrix.toarray())
    log.debug("\n詞彙：")
    for word, weight in zip(vocab, weights):
        log.debug(f"{word}: {weight}")


def get_sftp_data():
    """取得sftp資料
    Returns:
        model: 歷史推播訊息(ftp_push_notification)
    """
    # 建立 DbContext 物件
    db_context = DbContext()
    # 連線到資料庫
    db_context.connect()

    # 將時間格式化為 SQL 可接受的字串
    day_type = config("SFTP_DATE_TYPE")
    day_size = config("SFTP_DATE_RANGE", cast=int)
    (start_time, end_time) = get_date_range(day_type, day_size)

    if db_context.connection:
        query = "select * from ftp_push_notification fpn where fpn.push_date >= %s and fpn.push_date <= %s"
        data = db_context.execute_query(query, (start_time, end_time))
        result = [Ftp_Push_Notification(*row) for row in data]
        db_context.close()

        return result


def get_sftp_lightGBM(sftp_data):
    """分析推播資料
    使用排序分析權重
    Args:
        sftp_data (list): 取得分析資料
    """

    train_df = pd.DataFrame(sftp_data)

    tfidf = TfidfVectorizer(
        tokenizer=jieba_tokenizer, max_features=500, stop_words=None, ngram_range=(1, 2)
    )
    X_tfidf = tfidf.fit_transform(train_df["contents"])
    if config("DEBUG", cast=bool):
        show_segment_info(tfidf, X_tfidf)
    if config("DEBUG", cast=bool):
        save_segment_file(tfidf, X_tfidf, len(sftp_data))
    joblib.dump(tfidf, sftp_vectorizer_file_name)

    content_counts = Counter(train_df["contents"])
    train_df["click_count"] = train_df["contents"].map(content_counts)
    discretizer = KBinsDiscretizer(n_bins=10, encode="ordinal", strategy="quantile")
    train_df["label"] = discretizer.fit_transform(train_df[["click_count"]]).astype(int)

    # 分群
    group = train_df.groupby("member_code").size().tolist()

    train_data = lgb.Dataset(X_tfidf, label=train_df["label"], group=group)

    params = {
        "objective": "lambdarank",
        "metric": "ndcg",
        "boosting_type": "gbdt",
        "num_iterations": 500,
        "num_leaves": 31,
        "learning_rate": 0.05,
        "feature_fraction": 0.9,
        "bagging_fraction": 0.8,
        "verbose": -1,
        "random_state": 42,
    }

    model = lgb.train(params, train_data, num_boost_round=100)
    model.save_model(sftp_model_file_name)


def analysis_data(sftp_data):
    """分析推播資料
    Args:
        sftp_data(list): 取得分析資料
    Returns:
        pred_scores(list): 預測陣列
    """
    # 分析資料
    bst = lgb.Booster(model_file=sftp_model_file_name)

    tfidf = joblib.load(sftp_vectorizer_file_name)
    # TF-IDF 向量化新訊息（注意使用相同 tfidf）
    X_new = tfidf.transform(sftp_data)

    # 模型預測
    pred_scores = bst.predict(X_new)

    return pred_scores


def sftp_create_analysis_model():
    sftp_data = get_sftp_data()
    if sftp_data is None or not sftp_data:
        log.warning(f"沒有 sftp 資料可以分析")
        return
    # sftp_contents = sftp_demo_data()
    get_sftp_lightGBM(sftp_data)


def analysis_sftp_data(sftp_data):
    if sftp_data is None or not sftp_data:
        log.warning(f"沒有 sftp 資料可以分析")
        return
    contents = [item.get("content") for item in sftp_data]
    rates = analysis_data(contents)
    for model, rate in zip(sftp_data, rates):
        model["rate"] = rate

    result_df = pd.DataFrame(sftp_data).sort_values(by="rate", ascending=False)
    save_sftp_analysis_data(sftp_data)
    log.debug(f"result_df: \n{result_df}")

    return sftp_data
