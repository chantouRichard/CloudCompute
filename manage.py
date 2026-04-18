#!/usr/bin/env python
import os
import sys

# 添加这部分代码来加载 .env 文件
def load_env_file():
    """加载 .env 文件中的环境变量"""
    env_file = os.path.join(os.path.dirname(__file__), 'dev.env')
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    # 跳过注释行
                    if '=' in line:
                        key, value = line.split('=', 1)
                        # 移除可能的引号
                        value = value.strip().strip('"').strip("'")
                        os.environ[key] = value
                        print(f"Loaded: {key}")  # 可选，显示加载的变量

if __name__ == "__main__":
    load_env_file()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "settings")

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
