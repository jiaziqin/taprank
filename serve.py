import os
import socket

from app import create_app

app = create_app()

def get_local_ips():
    ips = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith('127.') and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    return ips

if __name__ == '__main__':
    port = 5000
    ips = get_local_ips()

    try:
        from waitress import serve
        print("=" * 50)
        print("  TapRank - 打字速度训练与排行榜系统")
        print("=" * 50)
        print()
        print("  本机访问:")
        print(f"    http://127.0.0.1:{port}")
        print()
        if ips:
            print("  局域网其他设备访问:")
            for ip in ips:
                print(f"    http://{ip}:{port}")
            print()
        print("  提示: 同一WiFi/网络下的手机、平板、电脑均可访问")
        print("  按 Ctrl+C 停止服务")
        print("=" * 50)
        serve(app, host='0.0.0.0', port=port, threads=4)
    except ImportError:
        print("waitress 未安装，回退到 Flask 开发服务器")
        app.run(debug=False, host='0.0.0.0', port=port)
