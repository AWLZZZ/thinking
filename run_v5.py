import subprocess
import time
import sys
import os

def run_backend():
    print("🚀 启动 FastAPI 后端...")
    return subprocess.Popen(
        ["D:\\Software\\uv\\bin\\uv.exe", "run", "python", "backend/main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

def run_frontend():
    print("🎨 启动 Vite + Vue 前端...")
    # Windows 下需要 shell=True 才能运行 npm
    return subprocess.Popen(
        ["npm", "run", "dev"],
        cwd="frontend",
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

if __name__ == "__main__":
    backend = run_backend()
    time.sleep(2) # 等待后端启动
    frontend = run_frontend()
    
    print("\n--- 🤖 问题呕吐机 V5.1 已就绪 ---")
    print("🌐 前端访问地址: http://127.0.0.1:8888")
    print("📡 后端服务端口: http://127.0.0.1:8005")
    print("----------------------------------\n")
    
    try:
        while True:
            # 简单输出日志
            b_line = backend.stdout.readline()
            if b_line: print(f"[Backend] {b_line.strip()}")
            
            f_line = frontend.stdout.readline()
            if f_line: print(f"[Frontend] {f_line.strip()}")
            
            if backend.poll() is not None or frontend.poll() is not None:
                break
    except KeyboardInterrupt:
        print("\n🛑 正在关闭系统...")
        backend.terminate()
        frontend.terminate()
