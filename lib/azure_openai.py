import json
import logging
from openai import AzureOpenAI
from lib.log import log
from tenacity import (
    retry,
    stop_after_attempt,
    wait_fixed,
    retry_if_exception_type,
)


def chat_with_azure_openai(
    api_key: str,
    endpoint: str,
    deployment: str,
    messages: list,
    response_format: dict = {"type": "json_object"},
    api_version: str = "2025-01-01-preview",
    temperature: float = 0.6,
    max_tokens: int = 16384,
    max_retries: int = 5,  # 新增參數：最大重試次數
    retry_delay_seconds: int = 6,  # 新增參數：每次重試的間隔時間
):
    client = AzureOpenAI(
        azure_endpoint=endpoint,
        api_key=api_key,
        api_version=api_version,
    )

    def log_retry_attempt(retry_state):
        """
        在每次重試前的等待期間，記錄自定義的錯誤訊息。
        """
        attempt = retry_state.attempt_number
        exception = retry_state.outcome.exception()

        # 獲取被重試函數的名稱，這裡是 '_call_openai_api'
        function_name = retry_state.fn.__name__

        # 你可以從 retry_state.args 或 retry_state.kwargs 獲取更多上下文資訊
        # 例如，獲取 messages 的前幾個字元作為參考
        # try:
        #     messages_preview = str(retry_state.kwargs.get('messages', ''))[:50] + "..."
        # except:
        #     messages_preview = "N/A"

        log.warning(
            f"重試呼叫 {function_name} (第 {attempt} 次嘗試失敗)。"
            f"錯誤類型: {type(exception).__name__}，"
            f"錯誤訊息: {exception}。",
            exc_info=True,  # 完整堆棧追蹤
            # f"傳入訊息預覽: {messages_preview}" # 如果你需要顯示訊息預覽
        )
        # 如果你想記錄完整的 traceback，可以像這樣
        # 但是 tenacity 默認會在錯誤訊息中包含 exception 的 repr() 形式，

    @retry(
        retry=retry_if_exception_type(Exception),  # 或更具體地捕獲 openai.OpenAIError
        stop=stop_after_attempt(max_retries),  # 重試 max_retries 次後停止
        wait=wait_fixed(retry_delay_seconds),  # 每次重試之間等待 retry_delay_seconds 秒
        reraise=True,  # 允許在重試次數達到上限後重新拋出最後一次的異常
        before_sleep=log_retry_attempt,
    )
    def _call_openai_api():
        """
        內部函數，執行實際的 OpenAI API 呼叫，由 tenacity 裝飾器管理重試。
        """
        log.debug("嘗試呼叫 Azure OpenAI API...")
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )
        return response

    try:
        response = _call_openai_api()

        # 取得模型的回覆內容
        response_content = response.choices[0].message.content
        log.debug(f"原始模型回覆內容:\n{response_content}\n---")

        # 嘗試解析 JSON 回覆
        try:
            json_response = json.loads(response_content)
            log.debug("成功解析的 JSON 回覆:")
            return json_response
        except json.JSONDecodeError as e:
            log.error(
                f"錯誤: 無法解析模型回覆為 JSON。可能是模型未遵循 JSON 格式要求。錯誤: {e}"
            )
            log.error(f"原始回覆: {response_content}")
            return None

    except Exception as e:
        log.debug(f"呼叫 Azure OpenAI API 失敗: {e}")
        return None
