# ============================================================
# tunnel.py - 用 Python 启动内网穿透
# 不需要手动配置 ngrok 认证令牌
# ============================================================

from pyngrok import ngrok
import time
import webbrowser
import socket

def main():
    print("=" * 50)
    print("🚀 启动内网穿透隧道...")
    print("=" * 50)
    
    # 检查 Flask 是否在运行（尝试连接 5000 端口）
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', 5000))
    sock.close()
    
    if result != 0:
        print("❌ 错误：Flask 服务未启动！")
        print("   请先运行 python app.py 启动服务")
        print("   然后再运行这个脚本")
        return
    
    print("✅ Flask 服务正在运行")
    print("📡 正在建立隧道...")
    
    try:
        # 使用 pyngrok 建立隧道
        public_url = ngrok.connect(5000)
        print("=" * 50)
        print("✅ 隧道建立成功！")
        print(f"🔗 公网链接：{public_url}")
        print("=" * 50)
        print("⚠️  注意：")
        print("   - 这个链接有效期有限，但足够测试使用")
        print("   - 保持这个黑框框运行，不要关闭")
        print("   - 按 Ctrl+C 可以停止隧道")
        print("=" * 50)
        
        # 自动打开浏览器
        webbrowser.open(str(public_url))
        
        # 保持运行
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n⏹️  正在关闭隧道...")
        ngrok.kill()
        print("✅ 隧道已关闭")
    except Exception as e:
        print(f"❌ 启动失败：{e}")
        print("\n💡 如果提示需要认证令牌，说明网络环境限制较严")
        print("   请使用局域网IP方案：")
        print("   1. 运行 ipconfig 查看你的 IPv4 地址")
        print("   2. 把 http://你的IP:5000 发给学生")

if __name__ == "__main__":
    main()