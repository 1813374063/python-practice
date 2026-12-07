# -*- coding: utf-8 -*-
"""
1.2_llm_client.py —— 一个够用的极简 LLM 客户端（约 100 行）

为什么自己写一个这么小的东西，而不装 openai 库？
    1. 你的 venv 里没装 openai，而且这个环境装不上；
    2. 更重要：看清「一次调用 = 一个 HTTP POST」之后，你以后换任何厂商都只改 3 行。
    DeepSeek / 通义 / 智谱 / OpenAI 的接口基本都长这样，都是 OpenAI 兼容格式。

它比裸 requests 多了三件事（也就是「生产可用」的最低要求）：
    1. 超时：网络卡住时不会挂死
    2. 重试：偶发网络抖动自动再来一次（只重试网络错误，不重试 4xx）
    3. 统计：累计 token 用量 —— 这是你在算成本时唯一能看的数据

密钥从哪来（按优先级）：
    1. 构造参数 api_key=...
    2. 环境变量 DEEPSEEK_API_KEY（官方约定名，必用；兼容读 LLM_API_KEY）
    3. 项目根目录的 key.txt（老方式，仅兼容用）
    设置方式见根目录 set-api-key.ps1。

单独运行这个文件会做一次自检（打印一次问答 + token 用量）。
"""

from pathlib import Path
import os
import time

import requests

# ---------------------------------------------------------------
# 配置
# ---------------------------------------------------------------
BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-chat"           # 平台支持的模型名；返回体里的 model 可能是具体版本号

# 密钥来源优先级：环境变量 > 老方式的 key.txt 明文文件
ENV_NAMES = ("DEEPSEEK_API_KEY", "LLM_API_KEY")
KEY_PATH = Path(__file__).resolve().parents[1] / "key.txt"   # 仅作兼容兜底，可为空

TIMEOUT = 60      # 秒。必设，否则网络一卡脚本就挂死
MAX_RETRY = 2     # 网络错误最多再试 2 次（总共 3 次）


def load_api_key() -> str:
    """按「环境变量 → key.txt」的顺序取密钥，都找不到就抛错。

    为什么优先环境变量：
        1. 明文文件容易误提交、误截图、误发群，且删了还有回收站；
        2. 换机器 / 换目录只改一次变量，代码不用动；
        3. CI、服务器上本来就只有环境变量这一条路。
    """
    for name in ENV_NAMES:
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()

    if KEY_PATH.exists():
        # .strip() 非常重要：记事本存的 key 常带换行，带换行的 key 会 401
        return KEY_PATH.read_text(encoding="utf-8").strip()

    raise FileNotFoundError(
        "没有找到 API Key。推荐两种做法（任选其一）：\n"
        "  1. 在本项目根目录运行  .\\set-api-key.ps1   （输入不回显、不落盘）\n"
        "  2. 手工设当前终端：       $env:DEEPSEEK_API_KEY = \"sk-...\"\n"
        "    永久写入用户变量：      [Environment]::SetEnvironmentVariable('DEEPSEEK_API_KEY','sk-...','User')\n"
        f"兼容老方式：也可以把 key 放进 {KEY_PATH}"
    )


class LLMClient:
    """只做一件事：把 messages 发出去，把回答文本拿回来。"""

    def __init__(self, api_key: str | None = None, model: str = MODEL):
        # 显式传入 > 环境变量 > key.txt；后面两种由 load_api_key() 统一处理
        self.api_key = api_key.strip() if api_key else load_api_key()
        self.model = model
        self.session = requests.Session()          # 复用连接，比每次新建快
        # 用量统计
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.calls = 0

    # -----------------------------------------------------------
    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> str:
        """发一次对话，返回模型说的话（字符串）。

        temperature=0   → 写 SQL / 做分类必须用；想要稳定可复现
        max_tokens      → 限制输出长度，省 token；None 表示用平台默认
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        last_err = None
        for attempt in range(1, MAX_RETRY + 2):       # 1, 2, 3
            try:
                resp = self.session.post(
                    f"{BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=TIMEOUT,
                )
            except requests.RequestException as e:
                # 网络层错误（超时、DNS、连接被重置）→ 值得重试
                last_err = e
                if attempt <= MAX_RETRY:
                    time.sleep(attempt)               # 1s, 2s 退避
                    continue
                raise RuntimeError(f"网络错误，已重试 {MAX_RETRY} 次：{e}") from e

            # 4xx 是「你请求写错了」，重试也没用，直接抛出并带上服务端的原话
            if 400 <= resp.status_code < 500:
                raise RuntimeError(f"HTTP {resp.status_code}：{resp.text[:300]}")
            # 5xx 是「服务端出问题」，值得重试
            if resp.status_code >= 500:
                last_err = f"HTTP {resp.status_code}"
                if attempt <= MAX_RETRY:
                    time.sleep(attempt)
                    continue
                raise RuntimeError(f"服务端错误：{last_err}")

            data = resp.json()
            break
        else:                                          # 理论上走不到
            raise RuntimeError(f"调用失败：{last_err}")

        self.calls += 1
        usage = data.get("usage") or {}
        self.prompt_tokens += usage.get("prompt_tokens", 0)
        self.completion_tokens += usage.get("completion_tokens", 0)

        choice = data["choices"][0]
        # finish_reason == "length" 说明输出被 max_tokens 截断了
        # 对 SQL 来说这等于「拿到半截 SQL」，必须让调用方知道
        if choice.get("finish_reason") == "length":
            print("[警告] 输出被 max_tokens 截断了，结果可能不完整")

        return choice["message"]["content"]

    # -----------------------------------------------------------
    def usage_report(self) -> str:
        total = self.prompt_tokens + self.completion_tokens
        return (f"调用 {self.calls} 次 | 输入 {self.prompt_tokens} + "
                f"输出 {self.completion_tokens} = {total} tokens")


# ---------------------------------------------------------------
# 自检：直接跑这个文件
# ---------------------------------------------------------------
if __name__ == "__main__":
    client = LLMClient()

    reply = client.chat(
        messages=[
            {"role": "system", "content": "你说话极简，不超过 20 个字。"},
            {"role": "user", "content": "用一句话说明你都能做什么？"},
        ],
        temperature=0,
        max_tokens=60,
    )
    print("模型回答：", reply)
    print(client.usage_report())
