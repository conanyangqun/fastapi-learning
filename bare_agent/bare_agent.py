# 裸写ReAct循环
import argparse
import os

from openai import OpenAI

client = OpenAI(
    api_key = os.environ.get("OPENAI_API_KEY"),
    model = os.environ.get("OPENAI_MODEL"),
    base_url = os.environ.get("OPENAI_BASE_URL"),
)

SYSTEM_PROMPT = """
你是一个多功能助手，可以帮用户完成各种问题。
"""

MAX_STEPS = 10

def agent(user_prompt):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

def main():
    argparser = argparse.ArgumentParser()
    argparser.add_argument("prompt", help="任务提示词")
    args = argparser.parse_args()
    agent(args.prompt)

if __name__ == '__main__':
    main()
