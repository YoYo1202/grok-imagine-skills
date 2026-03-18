import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

def get_bot_token():
    """从 .env 文件加载 Telegram Bot Token。"""
    env_path = Path(__file__).parent.parent / '.env'
    if not env_path.exists():
        print(f"❌ 错误: 在 {env_path.parent} 中未找到 .env 文件。")
        print("请创建一个 .env 文件，并填入 TG_BOT_TOKEN。")
        return None
    
    load_dotenv(env_path)
    token = os.getenv('TG_BOT_TOKEN')
    if not token:
        print("❌ 错误: .env 文件中未找到 TG_BOT_TOKEN 变量。")
        return None
    return token

def get_current_commands(token):
    """从 Telegram API 获取当前已注册的命令。"""
    url = f"https://api.telegram.org/bot{token}/getMyCommands"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            print(f"✅ 成功获取到 {len(data.get('result', []))} 条当前命令。")
            return data["result"]
        else:
            print(f"❌ 从 Telegram API 获取命令失败: {data.get('description')}")
            return None
    except requests.RequestException as e:
        print(f"❌ 网络请求失败: {e}")
        return None

def get_ideal_menu():
    """定义理想的命令顺序和中文描述。"""
    # 理想的排序
    order = [
        'new', 'stop', 'status', 'model', 'imagine', 'summarize', 'weather', 'github', 
        'gog', 'baidu_search', 'tavily_search', 'help', 'commands', 'usage', 
        'tts', 'approve', 'exec', 'allowlist', 'whoami', 'restart', 'reset', 
        'reasoning', 'compact', 'elevated', 'skill', 'kill', 'steer'
    ]
    
    # 中文翻译映射
    translations = {
        'new': '✨ 新会话',
        'stop': '⏹️ 停止任务',
        'status': '📊 查看状态',
        'model': '🤖 切换模型',
        'imagine': '🖼️ 生图/改图 (Grok Imagine)',
        'summarize': '📝 总结内容 (技能)',
        'weather': '☔ 查询天气 (技能)',
        'github': '🐙 GitHub助手 (技能)',
        'gog': '📦 Google套件 (技能)',
        'baidu_search': '🔍 百度搜索 (技能)',
        'tavily_search': '🔍 Tavily搜索 (技能)',
        'help': '❓ 帮助说明',
        'commands': '📜 指令列表',
        'usage': '📈 查看用量',
        'tts': '🗣️ 语音设置',
        'approve': '✅ 批准执行',
        'exec': '⚙️ 执行设置',
        'allowlist': '📝 权限名单',
        'whoami': '🆔 我是谁',
        'restart': '🔄 重启服务',
        'reset': '🗑️ 重置会话',
        'reasoning': '🤔 切换思考过程',
        'compact': '📦 压缩上下文',
        'elevated': '🛡️ 切换提升模式',
        'skill': '🏃 按名称运行技能',
        'kill': '🔪 终止子代理',
        'steer': '🧭 指导子代理'
    }
    
    return order, translations

def set_new_commands(token, commands):
    """将新的命令列表推送到 Telegram API。"""
    url = f"https://api.telegram.org/bot{token}/setMyCommands"
    headers = {"Content-Type": "application/json"}
    payload = {"commands": commands}
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            print("✅ 成功将新菜单推送到 Telegram！")
            return True
        else:
            print(f"❌ 推送新菜单失败: {data.get('description')}")
            return False
    except requests.RequestException as e:
        print(f"❌ 网络请求失败: {e}")
        return False

def main():
    print("--- 开始更新 Telegram 命令菜单 ---")
    
    token = get_bot_token()
    if not token:
        return

    # current_commands = get_current_commands(token) # 不再需要获取当前命令，因为我们将完全覆盖
    # if current_commands is None:
    #     return
        
    order, translations = get_ideal_menu()
    
    # 汉化并补充描述：直接根据理想顺序和翻译构建最终命令列表
    final_commands = []
    for cmd_name in order:
        description = translations.get(cmd_name, f"未提供 {cmd_name} 的描述") # 提供一个默认描述以防万一
        final_commands.append({
            "command": cmd_name,
            "description": description
        })
            
    print(f"🔄 整理出 {len(final_commands)} 条最终命令。")
    
    if set_new_commands(token, final_commands):
        print("--- 菜单更新成功 ---")
    else:
        print("--- 菜单更新失败 ---")

if __name__ == "__main__":
    main()
