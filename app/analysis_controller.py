from flask import Flask, jsonify, request
from logic.azure_openai_logic import sftp_openai
from logic.sftp_text_analysis_logic import (
    sftp_create_analysis_model,
    analysis_sftp_data,
)
from logic.push_analysis_logic import push_create_analysis_model, analysis_push_data
from lib.config import config
from lib.log import log
from logic.dict_expend import organize_file
import json

app = Flask(__name__)


@app.before_request
def check_api_enable():
    """檢查API是否啟用"""
    if config("API_ENABLE", cast=bool) == False:
        return jsonify({"error": "API is disabled in this environment"}), 503


@app.route("/api/sftp_create_model", methods=["POST"])
def sftp_create_model():
    """建立 SFTP 推測模型"""

    try:
        sftp_create_analysis_model()
        return {"message": "Success"}
    except Exception as ex:
        log.exception(f"非預期錯誤: {ex}")
        return {"message": "Fail"}


@app.route("/api/push_create_model", methods=["POST"])
def push_create_model():
    """建立 push 推測模型"""

    try:
        push_create_analysis_model()
        return {"message": "Success"}
    except Exception as ex:
        log.exception(f"非預期錯誤: {ex}")
        return {"message": "Fail"}


@app.route("/api/sftp_analysis_data", methods=["POST"])
def sftp_analysis_data():
    """分析 sftp 資料"""

    if request.is_json:
        try:
            data = request.get_json()
            analysis_sftp_data(data.get("sftp_data"))
            return jsonify({"message": "Success"}), 200
        except Exception as e:
            return jsonify({"error": f"Invalid JSON {e}"}), 400
    else:
        try:
            sftp_data = request.form.get("sftp_data")
            analysis_sftp_data(sftp_data)
        except Exception as e:
            return jsonify({"message": "Fail"}), 400


@app.route("/api/push_analysis_data", methods=["POST"])
def push_analysis_data():
    """分析 push 資料"""

    try:
        analysis_push_data()
        return {"message": "Success"}
    except Exception as ex:
        log.exception(f"非預期錯誤: {ex}")
        return {"message": "Fail"}


@app.route("/api/organize_dict", methods=["POST"])
def organize_dict():
    """彙整辭庫"""

    try:
        organize_file()
        return {"message": "Success"}
    except Exception as ex:
        log.exception(f"非預期錯誤: {ex}")
        return {"message": "Fail"}


@app.route("/api/ai", methods=["POST"])
def test_ai_api():
    response = sftp_openai()
    return {"message": "Success", "data": response}


def run_app():
    """啟動 Flask 應用程式。"""
    app.run(debug=True)
