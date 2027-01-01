# -*- coding: utf-8 -*-
"""
快速截图 Speed Screenshot 标注工具
- 全局快捷键 Ctrl+Shift+A 开始选区
- 选区后悬浮置顶窗口，可画笔标注、语音加文字
- 完成自动复制到剪贴板，ESC/取消放弃
"""
import sys
import os
import json
import time
import math
import threading
import subprocess
import ctypes
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QAction, QWidget,
    QPushButton, QColorDialog, QMessageBox, QStyle, QLabel,
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QSlider
)
from PyQt5.QtCore import Qt, QRect, QPoint, QPointF, QTimer, QThread, pyqtSignal, QObject, QByteArray, QSize, QRectF, QPropertyAnimation, QEasingCurve, QEvent, QAbstractNativeEventFilter
from PyQt5.QtGui import (
    QPainter, QPen, QColor, QPixmap, QIcon, QCursor, QFont, QPainterPath, QImage
)
from PyQt5.QtSvg import QSvgRenderer

# ---------- 图标 (Lucide风格SVG) ----------
def _svg_icon(svg_str, color, size=22):
    renderer = QSvgRenderer(QByteArray(svg_str.format(c=color).encode('utf-8')))
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p)
    p.end()
    return QIcon(pix)

_ICON_SVGS = {
    "mic": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/></svg>',
    "mic_red": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="{c}" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2" fill="none"/><line x1="12" x2="12" y1="19" y2="22" fill="none"/></svg>',
    "stop": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2" fill="{c}"/></svg>',
    "contrast": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="none" stroke="{c}" stroke-width="2.5"/><path d="M12 2a10 10 0 0 1 0 20Z" fill="{c}" stroke="none"/></svg>',
    "undo": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5v0a5.5 5.5 0 0 1-5.5 5.5H11"/></svg>',
    "redo": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m15 14 5-5-5-5"/><path d="M20 9H9.5A5.5 5.5 0 0 0 4 14.5v0A5.5 5.5 0 0 0 9.5 20h1.5"/></svg>',
    "check": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
    "x": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>',
    "keyboard": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M6 14h.01M18 14h.01M9 14h6"/></svg>',
    "rotate": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/></svg>',
    "mirror": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3"/><path d="M16 3h3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-3"/><path d="M12 2v2"/><path d="M12 8v2"/><path d="M12 14v2"/><path d="M12 20v2"/></svg>',
    "save": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="M7 10l5 5 5-5"/><path d="M12 15V3"/></svg>',
    "draw": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 13c2-4 4 4 6 0s4 3 6-1"/><path d="M15 8l5-5"/><path d="M20 3l1 1-5 5-1.5.5.5-1.5Z" fill="{c}" stroke="none"/></svg>',
    "text": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7V4h16v3"/><path d="M12 4v16"/><path d="M9 20h6"/></svg>',
    "translate": '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a15 15 0 0 1 0 18"/><path d="M12 3a15 15 0 0 0 0 18"/></svg>',
}

# ---------- 配置 ----------
BASE_DIR = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
_DEFAULT_CONFIG = {
    "voice_engine": "mimo",   # 语音识别引擎: "mimo" 或 "baidu"
    # 这里刻意不写任何密钥：开源分享的代码里不能带凭据。
    # 本机密钥请写在同目录的 config.json（首次运行会自动生成，可在托盘「配置密钥」里填）。
    "baidu_api": {
        "app_id": "",
        "api_key": "",
        "secret_key": ""
    },
    "mimo_api": {
        "api_key": ""
    },
    "hotkey": "<alt>+a",
    "translate_api": {
        "appid": "",
        "secret": ""
    },
    "pen": {
        "default_color": "#ff3b30",
        "default_width": 3
    },
    # 自动升级：发布版默认指向 jsDelivr CDN 上的版本清单，留空即可关掉检查；
    # 也可以改成共享盘目录（\\server\share\快速截图）或其它 http 地址。
    "update": {
        "source": "https://cdn.jsdelivr.net/gh/skeatx/speed-screenshot@main",
        "check_hours": 6,
        "snooze_until": 0
    }
}
_config_path = BASE_DIR / "config.json"
if not _config_path.exists():
    _config_path.write_text(json.dumps(_DEFAULT_CONFIG, ensure_ascii=False, indent=2), encoding="utf-8")


def _save_config():
    """把 CONFIG 写回 config.json（更新检查的"稍后提醒"时间要落盘）"""
    try:
        _config_path.write_text(json.dumps(CONFIG, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        _log_line("写 config.json 失败: %r" % (e,))

# ---------- 崩溃现场记录（Qt 致命错误 / Python 异常都落到 运行日志.txt）----------
_crash_log_file = None


def _install_crash_loggers():
    global _crash_log_file
    try:
        import faulthandler
        import traceback
        log_path = BASE_DIR / "运行日志.txt"
        try:
            if log_path.exists() and log_path.stat().st_size > 5 * 1024 * 1024:
                old = BASE_DIR / "运行日志.old.txt"
                if old.exists():
                    old.unlink()
                log_path.replace(old)
        except Exception:
            pass
        _crash_log_file = open(log_path, "a", encoding="utf-8", buffering=1)
        _crash_log_file.write("\n===== 启动 %s =====\n" % time.strftime("%Y-%m-%d %H:%M:%S"))

        # Python 层致命信号（段错误/abort）记录所有线程栈
        faulthandler.enable(file=_crash_log_file, all_threads=True)

        from PyQt5.QtCore import (qInstallMessageHandler, QtWarningMsg,
                                  QtCriticalMsg, QtFatalMsg)
        mode_tags = {QtWarningMsg: "WARN", QtCriticalMsg: "CRIT", QtFatalMsg: "FATAL"}

        def _qt_msg_handler(mode, ctx, msg):
            try:
                tag = mode_tags.get(mode)
                if not tag:
                    return
                _crash_log_file.write(f"[Qt{tag}] {msg}\n")
                if mode == QtFatalMsg:
                    _crash_log_file.write("--- 触发时的 Python 调用栈 ---\n")
                    _crash_log_file.write("".join(traceback.format_stack()))
                    faulthandler.dump_traceback(file=_crash_log_file, all_threads=True)
                _crash_log_file.flush()
            except Exception:
                pass

        qInstallMessageHandler(_qt_msg_handler)

        def _excepthook(t, v, tb):
            try:
                _crash_log_file.write("--- Python 未捕获异常 ---\n")
                _crash_log_file.write("".join(traceback.format_exception(t, v, tb)))
                _crash_log_file.flush()
            except Exception:
                pass

        sys.excepthook = _excepthook
        try:
            threading.excepthook = lambda args: _excepthook(args.exc_type, args.exc_value, args.exc_traceback)
        except Exception:
            pass
    except Exception:
        pass


_install_crash_loggers()


def _log_line(msg):
    """写一行带时间戳的运行日志（排查用，不影响功能）"""
    try:
        if _crash_log_file:
            _crash_log_file.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), msg))
            _crash_log_file.flush()
    except Exception:
        pass


CONFIG = json.loads(_config_path.read_text(encoding="utf-8"))

VOICE_ENGINE = CONFIG.get("voice_engine", "mimo")
MIMO_API_KEY = CONFIG.get("mimo_api", {}).get("api_key", "")
TRANS_APPID = CONFIG.get("translate_api", {}).get("appid", "")
TRANS_SECRET = CONFIG.get("translate_api", {}).get("secret", "")
print(f"[启动] 语音引擎: {VOICE_ENGINE}" + ("，MiMo已配置" if MIMO_API_KEY else "，MiMo未配置"), flush=True)
print(f"[启动] 百度翻译" + ("已配置" if TRANS_APPID and TRANS_SECRET else "未配置"), flush=True)

# ============================================================
# 自动升级：读更新源里的 version.json，有新版本就提示，确认后下载替换重启
# 更新源可以是共享盘目录（\\server\share\快速截图）或 http(s) 地址
# ============================================================
APP_VERSION = "1.6.3"
EXE_NAME = "快速截图.exe"


def _ver_key(s):
    """把 1.4.1 这类字符串变成可比较的元组；非数字段忽略"""
    parts = []
    for seg in str(s or "").strip().split("."):
        digits = "".join(ch for ch in seg if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def _update_source():
    cfg = CONFIG.get("update") or {}
    src = str(cfg.get("source") or "").strip()
    return src


def _read_manifest(src):
    """读更新源里的 version.json，返回 dict；读不到返回 None（静默失败）"""
    try:
        if src.lower().startswith("http"):
            from urllib.request import Request, urlopen
            url = src.rstrip("/") + "/version.json"
            req = Request(url, headers={"User-Agent": "SpeedScreenshot-Updater"})
            with urlopen(req, timeout=6) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))
        p = Path(src) / "version.json"
        if not p.exists():
            return None
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        _log_line("检查更新失败: %r" % (e,))
        return None


def _http_get_to(url, dest, timeout=30):
    """把 url 上的文件下载到 dest"""
    from urllib.request import Request, urlopen
    req = Request(url, headers={"User-Agent": "SpeedScreenshot-Updater"})
    with urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)


def _sha256_of(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 256), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _download_new_exe(src, manifest, dest):
    """把新版本 exe 取到 dest。三种写法都支持：
    1) exe 字段是文件名（共享盘 / 更新源同目录）；2) exe 字段是完整 URL（如 GitHub Release）；
    3) 额外给 mirror 镜像地址。按 exe → mirror 顺序试，每一步都校验 sha256，不符就换下一个。"""
    name = str(manifest.get("exe") or EXE_NAME)
    mirror = str(manifest.get("mirror") or "").strip()
    expect = str(manifest.get("sha256") or "").lower()
    from urllib.parse import quote
    cands = []
    if name.lower().startswith("http"):
        cands.append(name)
    elif src.lower().startswith("http"):
        cands.append(src.rstrip("/") + "/" + quote(name))
    else:
        cands.append("")                     # 空串 = 共享盘目录直接拷
    if mirror:
        cands.append(mirror if mirror.lower().startswith("http")
                     else src.rstrip("/") + "/" + quote(mirror))
    for idx, url in enumerate(cands):
        try:
            if url:
                _http_get_to(url, dest, 40 if idx else 30)
            else:
                import shutil
                src_p = Path(src) / name
                if not src_p.exists():
                    _log_line("更新包里找不到 %s" % name)
                    continue
                shutil.copy2(str(src_p), dest)
            if expect and _sha256_of(dest) != expect:
                _log_line("更新包校验不符（来源 %s），换下一个地址" % (url or "共享盘"))
                try:
                    os.remove(dest)
                except Exception:
                    pass
                continue
            return True
        except Exception as e:
            _log_line("下载更新失败（%s）: %r" % (url or "共享盘", e))
            try:
                if os.path.exists(dest):
                    os.remove(dest)
            except Exception:
                pass
    return False


def _spawn_self_replace(new_exe):
    """退出后由 PowerShell 脚本替换自身并重启；程序自己没法覆盖正在运行的 exe"""
    try:
        import tempfile, subprocess
        cur = Path(sys.executable)
        target = str(cur)
        # 目标文件名统一取 EXE_NAME：改名后的新版本落到新名字上，旧名字的 exe 顺手删掉
        dest = str(cur.parent / EXE_NAME)
        same_name = os.path.normcase(dest) == os.path.normcase(target)
        ps1 = Path(tempfile.gettempdir()) / ("ss_update_%d.ps1" % os.getpid())
        head = (
            "$ErrorActionPreference='SilentlyContinue'\r\n"
            "$target = %d\r\n"
            "while (Get-Process -Id $target -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 400 }\r\n"
            "Start-Sleep -Milliseconds 700\r\n"
            "Copy-Item -LiteralPath '%s' -Destination '%s' -Force\r\n"
            "Start-Process -FilePath '%s'\r\n"
            "Start-Sleep -Milliseconds 500\r\n"
        ) % (os.getpid(), new_exe.replace("'", "''"), dest.replace("'", "''"),
             dest.replace("'", "''"))
        old_del = "" if same_name else (
            "Remove-Item -LiteralPath '%s' -Force\r\n" % target.replace("'", "''"))
        tail = (
            "Remove-Item -LiteralPath '%s' -Force\r\n"
            "Remove-Item -LiteralPath $MyInvocation.MyCommand.Path -Force\r\n"
        ) % (new_exe.replace("'", "''"),)
        script = head + old_del + tail
        ps1.write_text(script, encoding="utf-8-sig")
        _log_line("准备替换自身并重启：新版本 %s" % new_exe)
        ps_exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                              "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        if not os.path.exists(ps_exe):
            ps_exe = "powershell"
        subprocess.Popen(
            [ps_exe, "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-WindowStyle", "Hidden", "-File", str(ps1)],
            creationflags=0x08000000,   # CREATE_NO_WINDOW
            close_fds=True)
        return True
    except Exception as e:
        _log_line("启动替换脚本失败: %r" % (e,))
        return False

# ---------- 百度语音 (voice_engine=baidu 时使用) ----------
try:
    from aip import AipSpeech
    APP_ID = CONFIG["baidu_api"]["app_id"]
    API_KEY = CONFIG["baidu_api"]["api_key"]
    SECRET_KEY = CONFIG["baidu_api"]["secret_key"]
    baidu_client = AipSpeech(APP_ID, API_KEY, SECRET_KEY)
    print(f"[启动] 百度语音已初始化, AppID={APP_ID}", flush=True)
except Exception as e:
    baidu_client = None
    print(f"[启动] 百度语音初始化失败: {e}", flush=True)


# ============================================================
# 录音 + 识别线程
# ============================================================
class VoiceWorker(QObject):
    finished = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.stop_event = threading.Event()

    def run(self):
        try:
            import sounddevice as sd
        except ImportError:
            self.failed.emit("未安装录音组件")
            return

        # 检查有没有可用的录音设备
        try:
            devices = sd.query_devices()
            has_mic = any(d['max_input_channels'] > 0 for d in devices)
            if not has_mic:
                self.failed.emit("未检测到麦克风设备，请用T文字输入")
                return
        except Exception:
            self.failed.emit("音频设备异常，请用T文字输入")
            return

        import numpy as np
        CHANNELS = 1
        RATE = 16000

        frames = []
        max_duration = 30
        start_time = time.time()

        def callback(indata, frames_count, time_info, status):
            frames.append(indata.copy())
            if self.stop_event.is_set() or (time.time() - start_time) > max_duration:
                raise sd.CallbackStop

        try:
            with sd.InputStream(samplerate=RATE, channels=CHANNELS,
                                blocksize=1024, dtype='int16', callback=callback):
                while not self.stop_event.is_set():
                    time.sleep(0.1)
                    if (time.time() - start_time) > max_duration:
                        break
        except Exception as e:
            self.failed.emit(f"录音失败: {e}")
            return

        duration = time.time() - start_time
        print(f"[语音] 录音时长: {duration:.1f}秒", flush=True)

        if not frames:
            self.failed.emit("没录到声音")
            return

        audio = np.concatenate(frames, axis=0)
        print(f"[语音] 采样点: {len(audio)}, 预期时长: {len(audio)/RATE:.1f}秒", flush=True)

        pcm_data = audio.tobytes()
        print(f"[语音] PCM字节数: {len(pcm_data)}", flush=True)

        if VOICE_ENGINE == "mimo":
            self._recognize_mimo(pcm_data, RATE)
        else:
            self._recognize_baidu(pcm_data, RATE)

    def _pcm_to_wav(self, pcm: bytes, rate=16000) -> bytes:
        import struct
        w = bytearray(b'RIFF')
        w += struct.pack('<I', 36 + len(pcm)); w += b'WAVE'
        # fmt chunk: 'fmt ' + size(16) + audio_format/channels/sample_rate/byte_rate/block_align/bits
        w += b'fmt ' + struct.pack('<I', 16) + struct.pack('<HHIIHH', 1, 1, rate, rate*2, 2, 16)
        w += b'data' + struct.pack('<I', len(pcm)) + pcm
        return bytes(w)

    def _recognize_mimo(self, pcm, rate):
        import base64, requests
        if not MIMO_API_KEY:
            self.failed.emit("MiMo语音未配置，请检查 config.json")
            return
        try:
            wav = self._pcm_to_wav(pcm, rate)
            b64 = base64.b64encode(wav).decode()
            payload = {
                "model": "mimo-v2.5-asr",
                "messages": [{
                    "role": "user",
                    "content": [{
                        "type": "input_audio",
                        "input_audio": {"data": "data:audio/wav;base64," + b64}
                    }]
                }],
                "asr_options": {"language": CONFIG.get("mimo_asr_language", "auto")}
            }
            r = requests.post(
                "https://api.xiaomimimo.com/v1/chat/completions",
                json=payload,
                headers={"api-key": MIMO_API_KEY, "Content-Type": "application/json"},
                timeout=60)
        except Exception as e:
            self.failed.emit(f"MiMo识别请求失败: {e}")
            return
        if r.status_code == 200:
            try:
                text = r.json()["choices"][0]["message"]["content"].strip()
            except Exception:
                self.failed.emit("MiMo识别响应解析失败")
                return
            if text:
                print(f"[语音] 识别结果(MiMo): {text}", flush=True)
                self.finished.emit(text)
            else:
                self.failed.emit("MiMo识别结果为空")
        else:
            try:
                err = r.json().get("error", {}).get("message", r.text[:200])
            except Exception:
                err = r.text[:200]
            self.failed.emit(f"MiMo识别失败({r.status_code}): {err}")

    def _recognize_baidu(self, pcm, rate):
        if baidu_client is None:
            self.failed.emit("百度语音未配置，请检查 config.json")
            return
        try:
            options = {
                'dev_pid': 1536,  # 普通话(纯中文，比中英混合更准)
                'cuid': 'screenshot_tool',
            }
            lm_id = CONFIG.get("baidu_api", {}).get("lm_id", "")
            if lm_id:
                options['lm_id'] = lm_id
            result = baidu_client.asr(pcm, 'pcm', rate, options)
        except Exception as e:
            self.failed.emit(f"识别请求失败: {e}")
            return
        if result.get("err_no") == 0:
            text = result["result"][0]
            print(f"[语音] 识别结果(百度): {text}", flush=True)
            self.finished.emit(text)
        else:
            self.failed.emit(f"识别失败: {result.get('err_msg')} (err_no={result.get('err_no')})")


# ============================================================
# 标注窗口
# ============================================================
# 上一次用过的标注风格（笔色 / 笔宽 / 字号），跨截图、跨窗口共享，
# 让下一次截图开局就沿用上次的设置，不用每次重新调。
_LAST_STYLE = {"color": None, "pen_width": 5, "font_size": 17, "hand": False}


def _remember_style(color=None, width=None, font=None, hand=None):
    if color is not None:
        try:
            _LAST_STYLE["color"] = QColor(color).name()
        except Exception:
            pass
    if width is not None:
        _LAST_STYLE["pen_width"] = int(width)
    if font is not None:
        _LAST_STYLE["font_size"] = int(font)
    if hand is not None:
        _LAST_STYLE["hand"] = bool(hand)


def _translate_zh2en(text):
    """百度翻译 zh→en（免费版）：appid + 密钥 签名。
    返回英文；失败/无网络/未配置 一律返回 None，绝不抛异常。"""
    import urllib.request, urllib.parse, hashlib
    try:
        if not TRANS_APPID or not TRANS_SECRET:
            _log_line("翻译跳过：未配置密钥")
            return None
        salt = str(int(time.time() * 1000))
        sign = hashlib.md5((TRANS_APPID + text + salt + TRANS_SECRET).encode('utf-8')).hexdigest()
        params = urllib.parse.urlencode({
            'q': text, 'from': 'zh', 'to': 'en',
            'appid': TRANS_APPID, 'salt': salt, 'sign': sign
        })
        url = 'https://fanyi-api.baidu.com/api/trans/vip/translate?' + params
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        # 超时压到 6 秒：断网时尽快失败，别让用户等着以为卡死
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read().decode('utf-8'))
        if 'trans_result' in data and data['trans_result']:
            return data['trans_result'][0]['dst']
        _log_line("翻译返回异常数据：%s" % str(data)[:200])
    except BaseException as e:
        _log_line("翻译异常（已捕获，不影响主进程）：%r" % (e,))
    return None


class TransWorker(QObject):
    """翻译放到后台线程跑：断网/超时时 GUI 不会卡住，也不会在异常路径上崩溃退出"""
    done = pyqtSignal(str, object)   # (英文, 请求时的上下文 dict)
    failed = pyqtSignal(str, object)

    def __init__(self, text, ctx):
        super().__init__()
        self._text = text
        self._ctx = ctx

    def run(self):
        try:
            en = _translate_zh2en(self._text)
        except BaseException as e:
            self.failed.emit("翻译异常：%s" % (e,), self._ctx)
            return
        if en:
            self.done.emit(en, self._ctx)
        else:
            self.failed.emit(
                "翻译失败，请检查网络后重试" if (TRANS_APPID and TRANS_SECRET)
                else "还没有配置翻译密钥。右键任务栏托盘图标 → 配置密钥（语音/翻译）。",
                self._ctx)


def _stroke_parts(stroke):
    """统一的线条取值：新数据是 (色, 宽, 点集, 是否手绘)，老数据 3 元组按非手绘处理"""
    if len(stroke) >= 4:
        return stroke[0], stroke[1], stroke[2], bool(stroke[3])
    return stroke[0], stroke[1], stroke[2], False


def _raw_xy(pts):
    """把 QPointF 列表拆成两个 float 列表（后续全用 float 运算，比反复调 .x()/.y() 快很多）"""
    xs = [0.0] * len(pts)
    ys = [0.0] * len(pts)
    for i, p in enumerate(pts):
        xs[i] = p.x()
        ys[i] = p.y()
    return xs, ys


def _resample_pts(pts, step=1.8):
    """Catmull-Rom 样条重采样：把稀疏的鼠标点连成真正连续的平滑曲线（不再是折线的弦），
    同时给出每点"运笔粗细因子"（点密=手慢=粗，点疏=手快=细）。
    返回 (QPointF 列表, 粗细因子列表)。"""
    xs, ys = _raw_xy(pts)
    n0 = len(xs)
    if n0 < 2:
        return [QPointF(x, y) for x, y in zip(xs, ys)], [1.0] * n0
    hypot = math.hypot
    fig = [1.0] * n0
    for i in range(n0):
        if i == 0:
            d = hypot(xs[1] - xs[0], ys[1] - ys[0])
        elif i == n0 - 1:
            d = hypot(xs[-1] - xs[-2], ys[-1] - ys[-2])
        else:
            d = (hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1])
                 + hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i])) / 2.0
        if d < 1.0:
            d = 1.0
        f = 1.30 - (d - 1.5) * 0.085
        fig[i] = 0.68 if f < 0.68 else (1.30 if f > 1.30 else f)
    ox = [xs[0]]
    oy = [ys[0]]
    fac = [fig[0]]
    for i in range(n0 - 1):
        i0 = i - 1 if i > 0 else 0
        i3 = i + 2 if i + 2 < n0 else n0 - 1
        ax, ay = xs[i0], ys[i0]
        bx, by = xs[i], ys[i]
        cx, cy = xs[i + 1], ys[i + 1]
        dx, dy = xs[i3], ys[i3]
        k = int(hypot(cx - bx, cy - by) / step)
        if k < 1:
            k = 1
        f1, f2 = fig[i], fig[i + 1]
        for j in range(1, k + 1):
            t = j / float(k)
            t2 = t * t
            t3 = t2 * t
            ox.append(0.5 * ((2 * bx) + (-ax + cx) * t
                             + (2 * ax - 5 * bx + 4 * cx - dx) * t2
                             + (-ax + 3 * bx - 3 * cx + dx) * t3))
            oy.append(0.5 * ((2 * by) + (-ay + cy) * t
                             + (2 * ay - 5 * by + 4 * cy - dy) * t2
                             + (-ay + 3 * by - 3 * cy + dy) * t3))
            fac.append(f1 * (1 - t) + f2 * t)
    return [QPointF(x, y) for x, y in zip(ox, oy)], fac


def _smooth_scalars(vals, passes=2):
    n = len(vals)
    if n < 3:
        return list(vals)
    for _ in range(passes):
        out = [vals[0]]
        out.extend((vals[i - 1] + 2 * vals[i] + vals[i + 1]) / 4.0 for i in range(1, n - 1))
        out.append(vals[-1])
        vals = out
    return vals


def _smooth_pts(pts, passes=2):
    """高斯加权平滑（1-4-6-4-1）：比三点平均更能压住鼠标抖动，边缘更顺不毛糙"""
    xs, ys = _raw_xy(pts)
    n = len(xs)
    if n < 3:
        return [QPointF(x, y) for x, y in zip(xs, ys)]
    for _ in range(passes):
        ox = [xs[0]]
        oy = [ys[0]]
        for i in range(1, n - 1):
            a = i - 2 if i >= 2 else 0
            e = i + 2 if i + 2 < n else n - 1
            ox.append((xs[a] + 4 * xs[i - 1] + 6 * xs[i] + 4 * xs[i + 1] + xs[e]) / 16.0)
            oy.append((ys[a] + 4 * ys[i - 1] + 6 * ys[i] + 4 * ys[i + 1] + ys[e]) / 16.0)
        ox.append(xs[-1])
        oy.append(ys[-1])
        xs, ys = ox, oy
    return [QPointF(x, y) for x, y in zip(xs, ys)]


def _hand_stamps(base_w, pts):
    """算出这一笔的笔尖采样：[(中心点, 半径)]。宽度按运笔快慢 + 起收笔笔锋变化。"""
    stamps, _ = _hand_stamps_ex(base_w, pts)
    return stamps


def _hand_radius(base_hw, s, total, taper_in, taper_out, fac):
    """单点笔尖半径：起收笔笔锋 + 运笔快慢（慢则粗、快则细）+ 极缓的呼吸起伏。
    全量渲染和实时预览共用这一个公式，保证预览和落笔完全一致。"""
    if s < taper_in:
        prof = 0.45 + 0.55 * (s / taper_in)
    elif total - s < taper_out:
        prof = 0.50 + 0.50 * ((total - s) / taper_out)
    else:
        prof = 1.0
    breathe = 1.0 + 0.045 * math.sin(6.283185307179586 * s / 240.0 + 0.7)
    r = base_hw * prof * fac * breathe
    if r < 0.35:
        r = 0.35
    return r


def _hand_stamps_ex(base_w, pts):
    """同上，另外返回"每段长度"便于增量渲染取尾部（内部全 float 运算，快约 3 倍）"""
    n_raw = len(pts)
    if n_raw < 2:
        return [], None
    base_hw = base_w / 2.0
    if base_hw < 0.6:
        base_hw = 0.6
    xs, ys = _raw_xy(pts)
    # --- 重采样（CR 样条 + 运笔粗细因子），全 float ---
    hypot = math.hypot
    fig = [1.0] * n_raw
    for i in range(n_raw):
        if i == 0:
            d = hypot(xs[1] - xs[0], ys[1] - ys[0])
        elif i == n_raw - 1:
            d = hypot(xs[-1] - xs[-2], ys[-1] - ys[-2])
        else:
            d = (hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1])
                 + hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i])) / 2.0
        if d < 1.0:
            d = 1.0
        f = 1.30 - (d - 1.5) * 0.085
        fig[i] = 0.68 if f < 0.68 else (1.30 if f > 1.30 else f)
    ox = [xs[0]]
    oy = [ys[0]]
    fac = [fig[0]]
    for i in range(n_raw - 1):
        i0 = i - 1 if i > 0 else 0
        i3 = i + 2 if i + 2 < n_raw else n_raw - 1
        ax, ay = xs[i0], ys[i0]
        bx, by = xs[i], ys[i]
        cx, cy = xs[i + 1], ys[i + 1]
        dx, dy = xs[i3], ys[i3]
        k = int(hypot(cx - bx, cy - by) / 1.8)
        if k < 1:
            k = 1
        f1, f2 = fig[i], fig[i + 1]
        for j in range(1, k + 1):
            t = j / float(k)
            t2 = t * t
            t3 = t2 * t
            ox.append(0.5 * ((2 * bx) + (-ax + cx) * t
                             + (2 * ax - 5 * bx + 4 * cx - dx) * t2
                             + (-ax + 3 * bx - 3 * cx + dx) * t3))
            oy.append(0.5 * ((2 * by) + (-ay + cy) * t
                             + (2 * ay - 5 * by + 4 * cy - dy) * t2
                             + (-ay + 3 * by - 3 * cy + dy) * t3))
            fac.append(f1 * (1 - t) + f2 * t)
    # --- 高斯平滑 4 遍 ---
    for _ in range(4):
        n = len(ox)
        sx = [ox[0]]
        sy = [oy[0]]
        for i in range(1, n - 1):
            a = i - 2 if i >= 2 else 0
            e = i + 2 if i + 2 < n else n - 1
            sx.append((ox[a] + 4 * ox[i - 1] + 6 * ox[i] + 4 * ox[i + 1] + ox[e]) / 16.0)
            sy.append((oy[a] + 4 * oy[i - 1] + 6 * oy[i] + 4 * oy[i + 1] + oy[e]) / 16.0)
        sx.append(ox[-1])
        sy.append(oy[-1])
        ox, oy = sx, sy
    fac = _smooth_scalars(fac, 8)
    n = len(ox)
    if n < 2:
        return [], None
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + hypot(ox[i] - ox[i - 1], oy[i] - oy[i - 1]))
    total = acc[-1] or 1.0
    taper_in = max(4.0, total * 0.07)
    taper_out = max(5.0, total * 0.16)
    out = []
    for i in range(n):
        s = acc[i]
        out.append((QPointF(ox[i], oy[i]),
                    _hand_radius(base_hw, s, total, taper_in, taper_out, fac[i])))
    return out, (acc, taper_out)


def _render_hand_pix(color, base_w, pts, dpr=1.0):
    """把一笔手绘渲染成小位图（缓存用），返回 (pixmap, x, y)"""
    import math
    stamps = _hand_stamps(base_w, pts)
    if not stamps:
        return None, 0, 0
    x0 = min(q.x() - r for q, r in stamps)
    y0 = min(q.y() - r for q, r in stamps)
    x1 = max(q.x() + r for q, r in stamps)
    y1 = max(q.y() + r for q, r in stamps)
    pad = 1.5
    x0, y0 = x0 - pad, y0 - pad
    w, h = (x1 - x0) + pad * 2, (y1 - y0) + pad * 2
    if w <= 0 or h <= 0:
        return None, 0, 0
    pm = QPixmap(int(math.ceil(w * dpr)), int(math.ceil(h * dpr)))
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(dpr)
    rp = QPainter(pm)
    rp.setRenderHint(QPainter.Antialiasing, True)
    rp.scale(dpr, dpr)
    rp.translate(-x0, -y0)
    rp.setPen(Qt.NoPen)
    rp.setBrush(color)
    for q, r in stamps:
        rp.drawEllipse(q, r, r)
    rp.end()
    return pm, int(math.floor(x0)), int(math.floor(y0))


def _draw_hand_stroke(p, color, base_w, pts):
    """iPad 风格笔触：笔尖沿线"盖章"（不走缓存版，用于拖动中的实时预览）"""
    stamps = _hand_stamps(base_w, pts)
    if not stamps:
        return
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    for q, r in stamps:
        p.drawEllipse(q, r, r)
    p.restore()


class _HandLive(object):
    """手绘预览的增量笔触缓存：每来一个鼠标点只补算尾部窗口，
    不再把整条线从头重采样/平滑一遍（原来长笔画会越画越卡）。"""

    KEEP = 70        # 尾部每帧重算的采样点数

    def __init__(self):
        self.clear()

    def clear(self):
        self.n = 0
        self.xs = []
        self.ys = []
        self.fig = []
        self.cx = []     # 已确认采样点（后续点确定后不再变）
        self.cy = []
        self.cf = []
        self.conf = 0
        self.sx = []     # 平滑后坐标（KEEP 以前的部分沿用上一帧）
        self.sy = []
        self.sfac = []
        self.acc = []

    def _fig(self, i, n):
        xs, ys = self.xs, self.ys
        hypot = math.hypot
        if i == 0:
            d = hypot(xs[1] - xs[0], ys[1] - ys[0])
        elif i == n - 1:
            d = hypot(xs[-1] - xs[-2], ys[-1] - ys[-2])
        else:
            d = (hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1])
                 + hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i])) / 2.0
        if d < 1.0:
            d = 1.0
        f = 1.03 - (d - 2.0) * 0.006
        return 0.97 if f < 0.97 else (1.03 if f > 1.03 else f)

    def _seg(self, i, out_x, out_y, out_f, n):
        xs, ys = self.xs, self.ys
        i0 = i - 1 if i > 0 else 0
        i3 = i + 2 if i + 2 < n else n - 1
        ax, ay = xs[i0], ys[i0]
        bx, by = xs[i], ys[i]
        cx, cy = xs[i + 1], ys[i + 1]
        dx, dy = xs[i3], ys[i3]
        k = int(math.hypot(cx - bx, cy - by) / 1.8)
        if k < 1:
            k = 1
        f1, f2 = self.fig[i], self.fig[i + 1]
        for j in range(1, k + 1):
            t = j / float(k)
            t2 = t * t
            t3 = t2 * t
            out_x.append(0.5 * ((2 * bx) + (-ax + cx) * t
                                + (2 * ax - 5 * bx + 4 * cx - dx) * t2
                                + (-ax + 3 * bx - 3 * cx + dx) * t3))
            out_y.append(0.5 * ((2 * by) + (-ay + cy) * t
                                + (2 * ay - 5 * by + 4 * cy - dy) * t2
                                + (-ay + 3 * by - 3 * cy + dy) * t3))
            out_f.append(f1 * (1 - t) + f2 * t)

    def stamps(self, base_w, pts):
        n = len(pts)
        if n < 2:
            self.clear()
            return []
        if n < self.n:
            self.clear()
        while len(self.xs) < n:
            p = pts[len(self.xs)]
            self.xs.append(p.x())
            self.ys.append(p.y())
        self.n = n
        while len(self.fig) < n - 1:
            self.fig.append(self._fig(len(self.fig), n))
        if len(self.fig) > n - 1:
            del self.fig[n - 1:]
        self.fig.append(self._fig(n - 1, n))
        if not self.cx:
            self.cx.append(self.xs[0])
            self.cy.append(self.ys[0])
            self.cf.append(self.fig[0])
        while self.conf < n - 2:            # 后续点在两点以后就固定了
            self._seg(self.conf, self.cx, self.cy, self.cf, n)
            self.conf += 1
        tx, ty, tf = [], [], []
        for i in range(self.conf, n - 1):    # 尾部两段每帧重算
            self._seg(i, tx, ty, tf, n)
        ox = self.cx + tx
        oy = self.cy + ty
        fac = self.cf + tf
        m = len(ox)
        if m < 2:
            return []
        ws = m - self.KEEP if m > self.KEEP else 0
        if len(self.sx) < ws or len(self.sfac) < ws or len(self.acc) < ws:
            ws = 0
        s0 = ws - 40 if ws > 40 else 0     # 4 遍高斯的边界墙离有效区 40 点
        bx, by = ox[s0:], oy[s0:]
        ln = len(bx)
        for _ in range(4):
            nbx = [bx[0]]
            nby = [by[0]]
            for i in range(1, ln - 1):
                a = i - 2 if i >= 2 else 0
                e = i + 2 if i + 2 < ln else ln - 1
                nbx.append((bx[a] + 4 * bx[i - 1] + 6 * bx[i] + 4 * bx[i + 1] + bx[e]) / 16.0)
                nby.append((by[a] + 4 * by[i - 1] + 6 * by[i] + 4 * by[i + 1] + by[e]) / 16.0)
            nbx.append(bx[-1])
            nby.append(by[-1])
            bx, by = nbx, nby
        self.sx = self.sx[:ws] + bx[ws - s0:]
        self.sy = self.sy[:ws] + by[ws - s0:]
        f0 = ws - 70 if ws > 70 else 0     # 8 遍平滑半径 64
        bf = fac[f0:]
        for _ in range(8):
            nf = [bf[0]]
            for i in range(1, len(bf) - 1):
                nf.append((bf[i - 1] + 2 * bf[i] + bf[i + 1]) / 4.0)
            nf.append(bf[-1])
            bf = nf
        self.sfac = self.sfac[:ws] + bf[ws - f0:]
        acc = self.acc[:ws] if len(self.acc) >= ws else []
        if not acc:
            acc = [0.0]
        hyp = math.hypot
        sx, sy = self.sx, self.sy
        for i in range(max(1, len(acc)), m):
            acc.append(acc[-1] + hyp(sx[i] - sx[i - 1], sy[i] - sy[i - 1]))
        self.acc = acc
        total = acc[-1] or 1.0
        base_hw = base_w / 2.0
        if base_hw < 0.6:
            base_hw = 0.6
        taper_in = max(4.0, total * 0.07)
        taper_out = max(5.0, total * 0.16)
        sfac = self.sfac
        out = []
        for i in range(m):
            s = acc[i]
            out.append((QPointF(sx[i], sy[i]),
                        _hand_radius(base_hw, s, total, taper_in, taper_out, sfac[i])))
        return out


class _JumpSlider(QSlider):
    """点哪跳哪的滑块。
    Qt 原生点轨道是按 pageStep 走一页，量程小时（比如 1~10）一点就直接跳到最大/最小；
    这里改成：按下即按点击位置定位，按住拖动持续跟随光标，手感是连续的。"""

    _HANDLE_W = 12

    def _value_at(self, x):
        span = max(1, self.width() - self._HANDLE_W)
        ratio = (float(x) - self._HANDLE_W / 2.0) / span
        ratio = 0.0 if ratio < 0 else (1.0 if ratio > 1 else ratio)
        lo, hi = self.minimum(), self.maximum()
        return int(round(lo + ratio * (hi - lo)))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.orientation() == Qt.Horizontal:
            self.setSliderDown(True)
            self.setValue(self._value_at(e.pos().x()))
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.isSliderDown():
            self.setValue(self._value_at(e.pos().x()))
            e.accept()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self.isSliderDown():
            self.setValue(self._value_at(e.pos().x()))
            self.setSliderDown(False)
            e.accept()
            return
        super().mouseReleaseEvent(e)



class AnnotateWindow(QWidget):
    # 文字最多能被拖出图片边缘多少像素。窗口大小随文字撑大，撑太大在 Windows 上
    # 移动窗口会抖，所以从源头限死一个合理的活动范围。
    _TEXT_DRAG_MARGIN = 300
    # 图片四周留白（正位状态）。以前是 max(w,h)*0.35 —— 全屏截图会算出 896px 的超大边距，
    # 窗口尺寸因此涨到 4352x2560（比屏幕大得多），每帧重绘要 85ms，一拖窗口就抖。
    # 线条本来就裁剪在图片内，边距只需要给文字和顶部动作条一点余地。
    _NORMAL_PAD = 24

    def __init__(self, pixmap: QPixmap, global_pos=None):
        super().__init__()
        self.origin_pix = pixmap
        self.strokes = []
        self.current_stroke = None
        self.texts = []  # 每项: (QPoint, str, QColor, wrap_x)  wrap_x=放置锚点x，移动不改变折行
        self.undo_history = []  # 快照列表: [(strokes_snapshot, texts_snapshot)]
        self.redo_stack = []
        self.pen_color = QColor(_LAST_STYLE.get("color") or CONFIG["pen"]["default_color"])
        self.color_list = [
            "#000000", "#FF3B30", "#FF9500", "#FFCC00",
            "#34C759", "#5AC8FA", "#007AFF", "#AF52DE", "#FFFFFF"
        ]
        self.pen_width = _LAST_STYLE.get("pen_width", 5)
        self.selected_stroke_idx = -1
        self.dragging_text_idx = -1
        self.dragging_stroke_idx = -1
        self._text_drag_expanded = False   # 拖字期间窗口已一次性扩到最大范围
        self.font_size = _LAST_STYLE.get("font_size", 17)
        self._rotation = 0.0
        self._rotating = False
        self._live = _HandLive()   # 手绘预览的增量笔触缓存

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)   # 要能收到 Delete 等按键

        # ---------- 工具栏（QGridLayout 自动布局）----------
        self._btn_style = """
            QPushButton { background: transparent; border: none; border-radius: 6px; }
            QPushButton:hover { background: #e8e8e8; }
            QPushButton:pressed { background: #d0d0d0; }
        """

        def _make_btn(key, tip, color="#333", size=38, icon=20):
            b = QPushButton(self)
            b.setFixedSize(size, 32)
            b.setIcon(_svg_icon(_ICON_SVGS[key], color, icon))
            b.setIconSize(QSize(icon, icon))
            b.setToolTip(tip)
            b.setStyleSheet(self._btn_style)
            b.setFocusPolicy(Qt.NoFocus)   # 别抢键盘焦点，否则点完按钮 Delete 键就失效
            b.setCursor(Qt.PointingHandCursor)
            return b

        # 色点
        self.btn_color = QPushButton(self)
        self.btn_color.setFixedSize(28, 28)
        self.btn_color.setFocusPolicy(Qt.NoFocus)
        self.btn_color.setToolTip("颜色（滚轮切换）")
        self.btn_color.setCursor(Qt.PointingHandCursor)
        self._update_color_btn()
        self.btn_color.clicked.connect(self._show_color_popup)
        self.color_popup = None

        # 手绘线条开关（开=笔触带手绘抖动，关=平直折线）
        self._hand = bool(_LAST_STYLE.get("hand", False))
        self.btn_hand = _make_btn("draw", "手绘线条：开 / 关（关闭为平直折线）")
        self.btn_hand.clicked.connect(self._toggle_hand)
        self._style_hand_btn()

        # 语音
        self.btn_voice = _make_btn("mic", "语音输入")
        self.btn_voice.clicked.connect(self.start_voice)

        # 文字
        self.btn_text = _make_btn("text", "添加文字")
        self.btn_text.clicked.connect(self._start_text_mode)

        # 翻译（激活后鼠标变地球，左键点文字即翻译；右键或再点按钮退出）
        self._translate_mode = False
        self.btn_translate = _make_btn("translate", "翻译成英文（点按钮激活，鼠标变地球；点文字即翻译；右键或再点退出）")
        self.btn_translate.clicked.connect(self._toggle_translate)

        # 反色
        self.btn_invert = _make_btn("contrast", "反色/恢复(CAD打印白底)")
        self.btn_invert.clicked.connect(self._cad_print)
        self._inverted = False
        self._original_pix = None

        # 字体大小滑块
        from PyQt5.QtWidgets import QSlider, QGridLayout
        self.font_slider = _JumpSlider(Qt.Horizontal, self)
        self.font_slider.setFixedSize(56, 20)
        self.font_slider.setRange(10, 24)
        self.font_slider.setValue(self.font_size)
        self.font_slider.setFocusPolicy(Qt.NoFocus)
        self.font_slider.setToolTip("文字大小")
        self.font_slider.valueChanged.connect(self._on_font_size)
        self.font_slider.setStyleSheet("""
            QSlider::groove:horizontal { height:3px; background:#ccc; border-radius:1px; }
            QSlider::handle:horizontal { background:#333; width:12px; height:12px;
                                         margin:-5px 0; border-radius:6px; }
            QSlider::sub-page:horizontal { background:#333; border-radius:1px; }
        """)

        # 数字框（撤销/重做）——已不显示在工具栏上，只是为了兼容旧引用保留对象
        self.undo_label = QLabel("0", self)
        self.undo_label.setFixedSize(40, 28)
        self.undo_label.setAlignment(Qt.AlignCenter)
        self.undo_label.setToolTip("滚轮上下滚动=撤销/重做")
        self.undo_label.setStyleSheet(
            "background:#e8e8e8; border-radius:6px; color:#333; font-size:13px;"
            "font-family:Microsoft YaHei; font-weight:bold;"
        )
        self.undo_label.hide()

        # 旋转
        self.btn_rotate = _make_btn("rotate", "旋转 90°")
        self.btn_rotate.installEventFilter(self)

        # 水平镜像
        self.btn_mirror = _make_btn("mirror", "水平镜像（左右翻转）")
        self.btn_mirror.clicked.connect(self._flip_horizontal)

        # 保存
        self.btn_save = _make_btn("save", "保存为图片（PNG/JPG）")
        self.btn_save.clicked.connect(self._save_image)

        # 完成
        self.btn_done = _make_btn("check", "完成")
        self.btn_done.clicked.connect(self.finish)

        # 工具栏容器
        self.toolbar = QWidget(self)
        self.toolbar.setStyleSheet("background: transparent;")
        lay = QGridLayout(self.toolbar)
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(6)
        widgets = [self.btn_color, self.btn_hand, self.btn_voice, self.btn_text, self.btn_translate,
                   self.btn_invert, self.font_slider,
                   self.btn_rotate, self.btn_mirror, self.btn_save, self.btn_done]
        for i, w in enumerate(widgets):
            lay.addWidget(w, 0, i, Qt.AlignVCenter)
        self.toolbar.adjustSize()

        # 工具栏自动隐藏（淡入淡出 + 悬停热区，鼠标停在按钮上时永远不会消失）
        self._toolbar_hidden = False
        self._tb_alpha = 1.0
        self._tb_effect = None
        self._fade_target = 1.0
        self._fade_timer = None
        self._hover_hot = True
        self._suppress_drag = False
        self._idle_timer = QTimer(self)
        self._idle_timer.setSingleShot(True)
        self._idle_timer.timeout.connect(self._hide_toolbar)
        # 轮询光标：鼠标移到按钮子控件上时 overlay 收不到 move 事件，靠它兜住
        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(70)
        self._hover_timer.timeout.connect(self._hover_tick)
        self._hover_timer.start()
        # 右键单击延迟切换（避免双击时误切换）
        self._right_timer = QTimer(self)
        self._right_timer.setSingleShot(True)
        self._right_timer.timeout.connect(self._do_right_switch)
        self._right_pending = None

        # 留边距防止旋转后切角。只留一点点：窗口越大，移动窗口时整窗重绘越慢、越抖
        import math
        self._pad = self._NORMAL_PAD
        self._win_drag_pm = None
        # 拖窗兜底巡检：松手事件万一丢了，也别让"暂停重绘"卡死界面
        self._drag_guard = QTimer(self)
        self._drag_guard.setInterval(200)
        self._drag_guard.timeout.connect(self._guard_window_drag)
        self._bump_h = 16          # 工具栏上方凸起把手的高度
        self.toolbar_h = 64        # 顶部预留：凸起 + 胶囊 + 间距
        win_w = max(pixmap.width() + self._pad * 2, self.toolbar.width() + 16)
        win_h = pixmap.height() + self.toolbar_h + self._pad
        self.setFixedSize(win_w, win_h)
        self._pix_x = (win_w - pixmap.width()) // 2
        self._pix_y = self.toolbar_h + 4
        if global_pos:
            self.move(global_pos.x() - self._pix_x, global_pos.y() - self._pix_y)
        else:
            self.move(QApplication.desktop().availableGeometry().center()
                      - self.rect().center())
        self._layout_toolbar()
        # 一上来就按「图片 + 常驻拖字余量」把窗口定到位：之后拖字/松手都不用再改窗口尺寸
        self._apply_content_layout()

        self.voice_thread = None
        self.voice_worker = None
        # 翻译线程 / 窗口内提示
        self._trans_worker = None
        self._trans_thread = None
        self._trans_release_timer = None
        self._toast_label = None
        self._toast_timer = None

    def _style_hand_btn(self):
        """手绘开关的视觉状态：开=蓝底白笔，关=灰白默认"""
        try:
            if self._hand:
                self.btn_hand.setIcon(_svg_icon(_ICON_SVGS["draw"], "#ffffff"))
                self.btn_hand.setStyleSheet(
                    "QPushButton{background:#007AFF; border:none; border-radius:4px;}"
                    "QPushButton:hover{background:#0069dd;}")
            else:
                self.btn_hand.setIcon(_svg_icon(_ICON_SVGS["draw"], "#333"))
                self.btn_hand.setStyleSheet(self._btn_style)
        except Exception:
            pass

    def _toggle_hand(self):
        self._hand = not self._hand
        _remember_style(hand=self._hand)
        self._style_hand_btn()
        self._show_toolbar()
        self._toast("手绘线条：已开启" if self._hand else "手绘线条：已关闭")

    def _on_font_size(self, v):
        self.font_size = v
        _remember_style(font=v)
        self.update()

    def _layout_toolbar(self):
        """工具栏位置由 _apply_content_layout 算好（_tb_local，窗口坐标），这里只负责摆上去。
        没算过时退回老规则：横向居中于图片、纵向压在内容上边缘之上。"""
        tbw = self.toolbar.width()
        p = getattr(self, '_tb_local', None)
        if p is None:
            cx = self._pix_x + self.origin_pix.width() / 2.0
            x = int(round(cx - tbw / 2.0))
            y = int(getattr(self, '_content_top', self.toolbar_h + 4)) - 48
        else:
            x, y = int(round(p.x())), int(round(p.y()))
        # 任何情况下都不能被窗口边界切掉
        x = max(0, min(x, max(0, self.width() - tbw)))
        y = max(0, min(y, max(0, self.height() - self.toolbar.height())))
        self.toolbar.move(x, y)

    def _start_window_drag(self, e):
        """开始拖整个窗口：优先用系统原生拖窗（startSystemMove）。
        原生拖窗由 Windows 直接搬窗口，比自己在 mouseMove 里逐帧 move() 顺滑得多。
        再把当前整窗画面抓成一张位图，拖动期间只贴这张图 —— 否则每帧都要
        重新画图片+线条+文字（实测整屏截图一次 85ms，约 11fps，看起来就是抖）。"""
        self._win_drag_pm = None
        self._drag_pos = e.globalPos() - self.frameGeometry().topLeft()
        self._native_moving = False
        try:
            wh = self.windowHandle()
            if wh is not None and wh.startSystemMove():
                self._native_moving = True
        except Exception:
            self._native_moving = False
        if self._native_moving:
            # 系统在搬窗口、画面内容完全不变 → 直接把重绘关掉，零开销，最顺
            try:
                self.setUpdatesEnabled(False)
            except Exception:
                pass
        else:
            # 回退到逐帧 move()：拖动期间只贴一张整窗位图，别每帧重画
            self._win_drag_pm = self._window_snapshot()
        self._drag_guard.start()
        return self._drag_pos

    def _guard_window_drag(self):
        """兜底巡检：松手事件丢失时（比如在窗口外松开），恢复状态与重绘开关"""
        if getattr(self, '_drag_pos', None) is None:
            self._drag_guard.stop()
            return
        try:
            import ctypes
            user32 = ctypes.windll.user32
            holding = (user32.GetAsyncKeyState(0x01) & 0x8000) or (user32.GetAsyncKeyState(0x04) & 0x8000)
            if holding:
                return
        except Exception:
            return
        try:
            del self._drag_pos
        except Exception:
            pass
        self._drag_guard.stop()
        self._end_window_drag()
        try:
            self.unsetCursor()
        except Exception:
            pass

    def _window_snapshot(self):
        """整窗截图（含透明边），拖动期间当画面贴上去用。
        先把缓存清空，grab() 才会真的走一遍绘制流程。"""
        self._win_drag_pm = None
        try:
            pm = self.grab()
            if not pm.isNull():
                return pm
        except Exception:
            pass
        return None

    def _end_window_drag(self):
        self._native_moving = False
        self._win_drag_pm = None
        try:
            self.setUpdatesEnabled(True)
        except Exception:
            pass
        self.update()

    def moveEvent(self, e):
        super().moveEvent(e)
        # 窗口被移动（包括系统原生拖窗）后刷新锚点，免得下次重排把图片/动作条拽回旧位置
        if getattr(self, '_in_layout', False):
            return
        try:
            self._tb_g = self.toolbar.mapToGlobal(QPoint(0, 0))
        except Exception:
            pass

    def _tb_strip_bottom(self):
        """工具栏区（含凸起把手）在窗口里的下边界，用于判断光标是否在顶部区域"""
        try:
            return int(self.toolbar.geometry().bottom() + self._bump_h + 8)
        except Exception:
            return self.toolbar_h

    def _capsule_rect(self):
        """胶囊本体的绘制矩形（窗口坐标）"""
        return QRectF(self.toolbar.geometry()).adjusted(-6, -2, 6, 2)

    def _bump_rect(self):
        """凸起把手的命中/绘制区域（窗口坐标）"""
        g = self._capsule_rect()
        bw = 64
        cx = g.center().x()
        return QRectF(cx - bw / 2 - 9, g.top() - self._bump_h, bw + 18, self._bump_h + 8)

    def _tb_hot(self):
        """光标是否落在工具栏热区（胶囊 + 凸起把手 + 顶部整条），留 10px 余量"""
        try:
            pos = self.mapFromGlobal(QCursor.pos())
        except Exception:
            return False
        if self.toolbar.geometry().adjusted(-10, -10, 10, 10).contains(pos):
            return True
        if self._bump_rect().adjusted(-10, -4, 10, 4).contains(QPointF(pos)):
            return True
        if pos.y() <= self._tb_strip_bottom():
            return True
        return False

    def _hover_tick(self):
        """只要光标在热区，工具栏就保持显示；离开超过 1.2 秒才淡出"""
        hot = self._tb_hot()
        self._hover_hot = hot
        if hot:
            self._idle_timer.stop()
            if self._toolbar_hidden or self._tb_alpha < 0.99:
                self._show_toolbar()
        elif not self._toolbar_hidden and not self._idle_timer.isActive():
            self._idle_timer.start(1200)

    def _fade_to(self, target):
        if abs(self._fade_target - target) < 0.01 and self._fade_timer is not None \
                and not self._fade_timer.isActive():
            return
        self._fade_target = target
        if self._fade_timer is None:
            self._fade_timer = QTimer(self)
            self._fade_timer.setInterval(16)
            self._fade_timer.timeout.connect(self._fade_step)
        if not self._fade_timer.isActive():
            self._fade_timer.start()

    def _fade_step(self):
        d = self._fade_target - self._tb_alpha
        if abs(d) <= 0.12:
            self._tb_alpha = self._fade_target
        else:
            self._tb_alpha += 0.18 if d > 0 else -0.18
        self._apply_tb_alpha()
        self.update()
        if abs(self._tb_alpha - self._fade_target) < 0.001:
            self._fade_timer.stop()

    def _apply_tb_alpha(self):
        try:
            from PyQt5.QtWidgets import QGraphicsOpacityEffect
            if self._tb_effect is None:
                self._tb_effect = QGraphicsOpacityEffect(self.toolbar)
                self.toolbar.setGraphicsEffect(self._tb_effect)
            self._tb_effect.setOpacity(max(0.0, min(1.0, self._tb_alpha)))
            if self._tb_alpha <= 0.02:
                self.toolbar.setVisible(False)
            else:
                self.toolbar.setVisible(True)
        except Exception:
            self.toolbar.setVisible(self._tb_alpha > 0.02)

    def _hide_toolbar(self):
        # 翻译模式期间工具栏保持显示，避免看起来像“退出了翻译”
        if self._translate_mode:
            return
        # 光标还在热区里就绝不隐藏（这是“点了按钮切不过去”的主因）
        if self._tb_hot():
            self._hover_hot = True
            self._idle_timer.start(1200)
            return
        # 录音中 / 颜色面板开着时也不隐藏
        if self.voice_thread and self.voice_thread.isRunning():
            return
        if self.color_popup and self.color_popup.isVisible():
            return
        self._toolbar_hidden = True
        self._fade_to(0.0)
        self.update()

    def _show_toolbar(self):
        self._toolbar_hidden = False
        self._tb_alpha = max(self._tb_alpha, 0.01)
        self._fade_to(1.0)
        self.toolbar.raise_()
        self.update()

    def _update_color_btn(self):
        # 圆形色点
        self.btn_color.setStyleSheet(
            f"background-color: {self.pen_color.name()}; border: 2px solid #ccc; border-radius: 14px;"
        )

    def _show_color_popup(self):
        if self.color_popup and self.color_popup.isVisible():
            self.color_popup.close()
            return
        from PyQt5.QtWidgets import QWidget, QGridLayout, QSlider, QLabel

        popup = QWidget(self)
        popup.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        popup.setAttribute(Qt.WA_TranslucentBackground, False)
        popup.setStyleSheet("background:white; border:none; border-radius:6px;")
        outer = QGridLayout(popup)
        outer.setSpacing(8)
        outer.setContentsMargins(8, 8, 8, 8)

        # 9个色点：第一排5个，第二排4个+预览圆点占第5格
        for i, hex_color in enumerate(self.color_list):
            row, col = divmod(i, 5)
            btn = QPushButton(popup)
            btn.setFixedSize(26, 26)
            if hex_color.upper() == "#FFFFFF":
                btn.setStyleSheet(
                    "background-color: #FFFFFF; border: 2px solid #333; border-radius: 13px;"
                )
            else:
                btn.setStyleSheet(
                    f"background-color: {hex_color}; border: none; border-radius: 13px;"
                )
            btn.clicked.connect(lambda checked, c=hex_color: self.set_color(c))
            outer.addWidget(btn, row, col)

        # 笔宽预览圆点放在第二排最后一格（row=1, col=4），和绿色对齐
        preview_lbl = QLabel(popup)
        preview_lbl.setFixedSize(26, 26)
        preview_lbl.setStyleSheet("background:transparent;")
        def update_preview(w):
            d = max(4, min(20, w * 2.0))
            pix = QPixmap(26, 26)
            pix.fill(Qt.white)
            pp = QPainter(pix)
            pp.setRenderHint(QPainter.Antialiasing)
            pp.setBrush(QColor("#333"))
            pp.setPen(Qt.NoPen)
            pp.drawEllipse(QRectF((26-d)/2, (26-d)/2, d, d))
            pp.end()
            preview_lbl.setPixmap(pix)
        update_preview(self.pen_width)
        outer.addWidget(preview_lbl, 1, 4)

        # 第三排：笔宽滑块居中
        pen_slider = _JumpSlider(Qt.Horizontal, popup)
        pen_slider.setFixedWidth(130)
        pen_slider.setRange(1, 10)
        pen_slider.setValue(self.pen_width)
        pen_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 3px; background: #ddd; border-radius: 1px; }
            QSlider::handle:horizontal { background: #333; width: 12px; height: 12px; margin: -5px 0; border-radius: 6px; }
            QSlider::sub-page:horizontal { background: #333; border-radius: 1px; }
        """)
        def on_width(w):
            self.pen_width = w
            update_preview(w)
            _remember_style(width=w)
            # 如果此时有一条线是选中状态，拖滑块就直接改这条线的粗细
            self._resize_selected_stroke(w)
        pen_slider.valueChanged.connect(on_width)
        pen_slider.sliderPressed.connect(self._begin_width_drag)
        pen_slider.sliderReleased.connect(self._end_width_drag)
        # 居中：跨5列
        outer.addWidget(pen_slider, 2, 0, 1, 5, Qt.AlignHCenter)

        popup.adjustSize()
        # 第一列色点中心与 btn_color 中心对齐
        btn_center_x = self.btn_color.mapToGlobal(QPoint(14, 0)).x()
        first_col_center_in_popup = 8 + 13
        x = btn_center_x - first_col_center_in_popup
        y = self.btn_color.mapToGlobal(self.btn_color.rect().bottomLeft()).y() + 2
        self.color_popup = popup
        # 打开色盘期间工具栏保持显示，不自动隐藏
        self._idle_timer.stop()
        popup.installEventFilter(self)
        popup.move(x, y)
        popup.show()

    def _color_icon(self, hex_color):
        from PyQt5.QtGui import QPixmap, QIcon
        pix = QPixmap(24, 24)
        pix.fill(QColor(hex_color))
        return QIcon(pix)

    def set_color(self, hex_color):
        self.pen_color = QColor(hex_color)
        _remember_style(color=hex_color)
        self._update_color_btn()
        # 编辑文字时，色盘选色实时应用到编辑框全部文字
        self._apply_color_to_edit(self.pen_color)
        # 选中线条时，色盘选色直接改这条线的颜色
        self._recolor_selected_stroke(self.pen_color)
        if self.color_popup:
            self.color_popup.close()

    def _recolor_selected_stroke(self, color):
        """把选中的线条改成新颜色，并计入撤销；无选中或颜色未变则不动。"""
        idx = getattr(self, 'selected_stroke_idx', -1)
        if idx < 0 or idx >= len(self.strokes):
            return False
        te = getattr(self, '_text_edit', None)
        if te is not None and te.isVisible():
            return False
        old_color, width, pts, hand = _stroke_parts(self.strokes[idx])
        if old_color.name().upper() == QColor(color).name().upper():
            return False
        import copy
        before = (copy.deepcopy(self.strokes), copy.deepcopy(self.texts))
        self.strokes[idx] = (QColor(color), width, pts, hand)
        self.undo_history.append(before)
        self.redo_stack.clear()
        self._update_undo_label()
        self.update()
        return True

    def _apply_color_to_edit(self, color):
        """编辑文字时，把颜色实时应用到编辑框全部文字，并记录该文字的新颜色。"""
        te = getattr(self, '_text_edit', None)
        if te is not None and te.isVisible():
            from PyQt5.QtGui import QTextCursor, QTextCharFormat
            cur = te.textCursor()
            cur.select(QTextCursor.Document)
            fmt = QTextCharFormat()
            fmt.setForeground(color)
            cur.mergeCharFormat(fmt)
            te.setTextCursor(cur)
            te._edit_color = color.name().upper()

    def _begin_width_drag(self):
        """开始拖笔宽滑块：先拍一张快照，整段拖动只记一次撤销。"""
        self._width_before = None
        idx = getattr(self, 'selected_stroke_idx', -1)
        te = getattr(self, '_text_edit', None)
        if te is not None and te.isVisible():
            return
        if 0 <= idx < len(self.strokes):
            import copy
            self._width_before = (copy.deepcopy(self.strokes), copy.deepcopy(self.texts))

    def _end_width_drag(self):
        before = getattr(self, '_width_before', None)
        self._width_before = None
        if before is None:
            return
        idx = getattr(self, 'selected_stroke_idx', -1)
        if idx < 0 or idx >= len(self.strokes) or idx >= len(before[0]):
            return
        try:
            old_w = float(before[0][idx][1])
            new_w = float(self.strokes[idx][1])
        except Exception:
            return
        if abs(old_w - new_w) < 0.01:
            return      # 只是点了一下没改粗细，不占一条撤销记录
        self.undo_history.append(before)
        self.redo_stack.clear()
        self._update_undo_label()

    def _resize_selected_stroke(self, width):
        """把选中线条的粗细改成 width（拖动过程中实时改，撤销在松手时记）。"""
        idx = getattr(self, 'selected_stroke_idx', -1)
        if idx < 0 or idx >= len(self.strokes):
            return False
        te = getattr(self, '_text_edit', None)
        if te is not None and te.isVisible():
            return False
        try:
            color, old_w, pts, hand = _stroke_parts(self.strokes[idx])
        except Exception:
            return False
        if abs(float(old_w) - float(width)) < 0.01:
            return False
        self.strokes[idx] = (color, int(width), pts, hand)
        self.update()
        return True

    def _on_pen_width(self, w):
        self.pen_width = w
        _remember_style(width=w)

    def _cad_print(self):
        """CAD打印效果：黑底彩线 → 白底黑线（二值化），再按恢复"""
        from PyQt5.QtGui import QImage
        if not self._inverted:
            # 保存原图
            self._original_pix = QPixmap(self.origin_pix)
            img = self.origin_pix.toImage()
            w, h = img.width(), img.height()
            for y in range(h):
                for x in range(w):
                    c = img.pixelColor(x, y)
                    gray = (c.red() + c.green() + c.blue()) // 3
                    if gray > 100:
                        img.setPixelColor(x, y, QColor(0, 0, 0))
                    else:
                        img.setPixelColor(x, y, QColor(255, 255, 255))
            self.origin_pix = QPixmap.fromImage(img)
            self._inverted = True
            self.btn_invert.setIcon(_svg_icon(_ICON_SVGS["contrast"], "#ffffff"))
            self.btn_invert.setStyleSheet(
                "QPushButton{background:#07c160; border:none; border-radius:4px;}"
                "QPushButton:hover{background:#06ad56;}"
            )
        else:
            # 恢复原图
            self.origin_pix = QPixmap(self._original_pix)
            self._inverted = False
            self.btn_invert.setIcon(_svg_icon(_ICON_SVGS["contrast"], "#333"))
            self.btn_invert.setStyleSheet(self._btn_style)
        self.update()

    def start_voice(self):
        if self.voice_thread and self.voice_thread.isRunning():
            return
        if VOICE_ENGINE == 'mimo' and not MIMO_API_KEY:
            QMessageBox.information(
                self, "语音未配置",
                "还没有配置语音识别密钥。\n右键任务栏托盘图标 → 配置密钥（语音/翻译）。")
            return
        self.voice_pending_pos = None
        self.btn_voice.setIcon(_svg_icon(_ICON_SVGS["mic_red"], "#fa5151"))
        self.btn_voice.setEnabled(False)
        self.setCursor(QCursor(Qt.CrossCursor))
        self._voice_mode = True
        self.update()

    def _start_text_mode(self):
        self._text_mode = True
        self.setCursor(QCursor(Qt.IBeamCursor))
        self.update()

    def _show_text_editor(self, img_pt, existing_text="", existing_idx=-1, existing_color=None):
        """在截图上直接弹出输入框，和最终效果一致；existing_idx>=0时编辑已有文字"""
        import math
        from PyQt5.QtWidgets import QTextEdit
        from PyQt5.QtGui import QFont as QF
        from PyQt5.QtGui import QFontMetrics

        # 先清理旧的输入框
        if hasattr(self, '_text_edit') and self._text_edit:
            self._text_edit.deleteLater()
            self._text_edit = None

        # 计算旋转后的窗口位置
        cx = self._pix_x + self.origin_pix.width() / 2
        cy = self._pix_y + self.origin_pix.height() / 2
        dx = img_pt.x() - self.origin_pix.width() / 2
        dy = img_pt.y() - self.origin_pix.height() / 2
        a = math.radians(self._rotation)
        wx = cx + dx * math.cos(a) - dy * math.sin(a)
        wy = cy + dx * math.sin(a) + dy * math.cos(a)

        # 计算文字行数和高度（和paintEvent里一致）
        fm = QFontMetrics(QF("Microsoft YaHei", self.font_size, QF.Bold))
        line_h = int(self.font_size * 1.8)
        if existing_idx >= 0 and existing_idx < len(self.texts):
            anchor_x = self.texts[existing_idx][3]
        else:
            anchor_x = img_pt.x()
        max_w = self._wrap_max_width(anchor_x, fm)
        lines = self._wrap_text(existing_text, fm, max_w) if existing_text else [""]
        total_h = len(lines) * line_h

        # 编辑已有文字时用原颜色，新输入用当前色盘
        c = QColor(existing_color) if existing_color else QColor(self.pen_color)
        hex_c = c.name()

        from PyQt5.QtGui import QTextOption, QTextBlockFormat, QTextCursor

        self._text_edit = QTextEdit(self)
        # 文字到达边框(画布可用宽度 max_w)才自动提行，未到达不提行；
        # 自动提行后仍可自由编辑，缩短文字时折行会自动合并(即取消提行)。
        # 用 WrapAnywhere，与 paintEvent 里 _wrap_text(按字符折行) 的折行位置保持一致。
        self._text_edit.setWordWrapMode(QTextOption.WrapAnywhere)
        # 编辑框宽度 = 画布可用宽度(max_w)：编辑时折行位置与最终渲染完全一致(语音断句可见)，
        # 同时保证文字未到边框时不折行。
        self._text_edit.setFixedSize(max_w, total_h + 4)
        self._text_edit.setStyleSheet(
            "QTextEdit{background:transparent; border:none; margin:0px; padding:0px;"
            "font-family:Microsoft YaHei; font-weight:bold; color:%s;"
            "selection-background-color:#999;}" % hex_c
        )
        self._text_edit.setFont(QF("Microsoft YaHei", self.font_size, QF.Bold))
        self._text_edit.document().setDocumentMargin(0)
        self._text_edit.setPlainText(existing_text)
        # 行高固定为 line_h，与 paintEvent 渲染行距一致（避免编辑时行距缩短）
        block_fmt = QTextBlockFormat()
        block_fmt.setLineHeight(line_h, QTextBlockFormat.FixedHeight)
        cur = self._text_edit.textCursor()
        cur.select(QTextCursor.Document)
        cur.setBlockFormat(block_fmt)
        # 光标移到末尾
        cur = self._text_edit.textCursor()
        cur.movePosition(cur.End)
        self._text_edit.setTextCursor(cur)
        # 位置：第一行文字顶部与渲染文字顶部精确对齐（位置不变）
        # 渲染顶部 = wy - total_h/2 + font_size - ascent（见paintEvent/_text_window_rect），
        # QTextEdit 无内边距时首行文字顶部=控件顶部，故 move 到渲染顶部，文字原地不动
        self._text_edit.move(int(wx), int(wy - total_h / 2 + self.font_size - fm.ascent()))
        self._text_edit.setFocus()
        self._text_edit._img_pt = img_pt
        self._text_edit._edit_idx = existing_idx
        self._text_edit.setVerticalScrollBarPolicy(1)  # ScrollBarAlwaysOff
        self._text_edit.setHorizontalScrollBarPolicy(1)
        self._text_edit.installEventFilter(self)
        # 内容变化时自动调整高度（宽度固定为画布可用宽度，折行位置随内容调整）
        def _adjust_h():
            doc_h = self._text_edit.document().size().height()
            self._text_edit.setFixedHeight(int(doc_h + 4))
        self._text_edit.textChanged.connect(_adjust_h)
        self._text_edit.show()
        # 立即重绘主窗口，跳过正在编辑的文字（否则旧文字残影会透过透明编辑框）
        self.update()

    def eventFilter(self, obj, e):
        # 输入框里按ESC结束编辑
        if obj == getattr(self, '_text_edit', None):
            if e.type() == QEvent.KeyPress:
                if e.key() == Qt.Key_Escape:
                    self._on_text_editing_finished()
                    return True
            # 记下输入法里还没上屏的拼音串：点勾时若候选还没确认，用这串兜底，避免字丢
            if e.type() == QEvent.InputMethod:
                try:
                    obj._pending_preedit = e.preeditString() or ""
                except Exception:
                    obj._pending_preedit = ""
        # 色盘关闭后恢复工具栏自动隐藏计时
        if obj == getattr(self, 'color_popup', None):
            if e.type() == QEvent.Hide:
                self._idle_timer.start(1500)
                return False
        if obj == self.btn_rotate:
            if e.type() == QEvent.MouseButtonPress:
                self._pre_btn_global = self.btn_rotate.mapToGlobal(QPoint(0, 0))
                self._commit_open_text_edit()   # 先把正在输入的字落定，免得跟着旋转跑丢
                self._rotation += 90
                self._adjust_for_rotation()
                self.update()
                return True
        return super().eventFilter(obj, e)

    def _commit_open_text_edit(self):
        """把还开着的文字输入框内容提交进 texts（含输入法里尚未上屏的拼音）。

        没点画布空白就直接点"勾"或"保存"时，必须走这一步，否则刚输入的文字会丢。
        """
        ed = getattr(self, '_text_edit', None)
        if not ed:
            return
        try:
            # 先让输入框失焦：输入法收到焦点变化会把候选框里的字上屏
            ed.clearFocus()
            QApplication.processEvents()
        except Exception:
            pass
        try:
            self._on_text_editing_finished()
            QApplication.processEvents()
        except Exception:
            _log_line("提交文字失败: %s" % sys.exc_info()[1])

    def _on_text_editing_finished(self):
        if not hasattr(self, '_text_edit') or not self._text_edit:
            return
        text = self._text_edit.toPlainText().strip()
        # 输入法里还没上屏的拼音（候选状态）一起补进来，否则这段字会随输入框一起消失
        pend = (getattr(self._text_edit, '_pending_preedit', '') or '').strip()
        if pend and pend not in text:
            text = (text + pend) if text else pend
        pt = self._text_edit._img_pt
        edit_idx = self._text_edit._edit_idx
        edit_color = getattr(self._text_edit, '_edit_color', None)
        self._text_edit.deleteLater()
        self._text_edit = None
        if edit_idx >= 0 and edit_idx < len(self.texts):
            # 编辑已有文字：只有内容真正变化才记录撤销，否则直接退出
            old_pt, old_text, old_color, old_wrap_x = self.texts[edit_idx]
            # 没改文字、也没改颜色：视为无实质动作，不记录撤销（忽略"空步骤"）
            if not text or (text == old_text and not edit_color):
                self.update()
                return
            self._snapshot()
            new_color = QColor(edit_color) if edit_color else old_color
            self.texts[edit_idx] = (pt, text, new_color, old_wrap_x)
        else:
            # 新输入文字：非空才算一次实质操作
            if not text:
                self.update()
                return
            self._snapshot()
            self.texts.append((pt, text, QColor(self.pen_color), pt.x()))
        self._fit_content_to_window(True)   # 字变长/换了行数后窗口可能要变大，别让字被窗口切掉
        self.update()

    def _start_recording(self, pos):
        # 上一次识别线程没结束就重开，QThread 可能在运行中被回收（Qt 会直接 abort）
        if getattr(self, 'voice_thread', None) is not None:
            try:
                if self.voice_thread.isRunning():
                    if self.voice_worker:
                        self.voice_worker.stop_event.set()
                    self.voice_thread.quit()
                    if not self.voice_thread.wait(3000):
                        return
            except RuntimeError:
                pass
        self._voice_mode = False
        self.setCursor(QCursor(Qt.ArrowCursor))
        self.btn_voice.setIcon(_svg_icon(_ICON_SVGS["stop"], "#fa5151"))
        self.btn_voice.setEnabled(True)
        self.btn_voice.clicked.disconnect()
        self.btn_voice.clicked.connect(self._stop_recording)
        self.voice_pending_pos = pos
        self.voice_worker = VoiceWorker()
        self.voice_thread = QThread()
        self.voice_worker.moveToThread(self.voice_thread)
        self.voice_thread.started.connect(self.voice_worker.run)
        self.voice_worker.finished.connect(self.on_voice_text)
        self.voice_worker.failed.connect(self.on_voice_fail)
        self.voice_worker.finished.connect(self.voice_thread.quit)
        self.voice_worker.failed.connect(self.voice_thread.quit)
        self.voice_thread.start()

    def _stop_recording(self):
        if self.voice_worker:
            self.voice_worker.stop_event.set()
        self.btn_voice.setEnabled(False)

    def on_voice_text(self, text):
        self.btn_voice.setIcon(_svg_icon(_ICON_SVGS["mic"], "#333"))
        self.btn_voice.clicked.disconnect()
        self.btn_voice.clicked.connect(self.start_voice)
        self.btn_voice.setEnabled(True)
        # 简单加标点：结尾加句号，长句中间加逗号
        text = text.strip()
        if text and text[-1] not in "。，；：！？.,;:!?":
            text += "。"
        pt = self.voice_pending_pos or QPointF(self.origin_pix.width() / 2,
                                               self.origin_pix.height() / 3)
        self._snapshot()
        self.texts.append((pt, text, QColor(self.pen_color), pt.x()))
        self._fit_content_to_window(True)
        self.update()

    def on_voice_fail(self, msg):
        self.btn_voice.setIcon(_svg_icon(_ICON_SVGS["mic"], "#333"))
        self.btn_voice.clicked.disconnect()
        self.btn_voice.clicked.connect(self.start_voice)
        self.btn_voice.setEnabled(True)
        QMessageBox.warning(self, "语音识别", msg)

    def _wrap_text(self, text, fm, max_w):
        """按最大宽度自动换行，保留手动换行符"""
        lines = []
        for raw_line in text.split('\n'):
            current = ""
            for ch in raw_line:
                if fm.horizontalAdvance(current + ch) > max_w:
                    lines.append(current)
                    current = ch
                else:
                    current += ch
            lines.append(current)
        return lines

    def _wrap_max_width(self, anchor_x, fm):
        """折行边界：文字从折行锚点 anchor_x（放置点）往右写，到画布右缘留一个字宽就自动折行，绝不超出边框。
        锚点固定为放置时的 x，移动文字不改变它，从而保持折行位置不变。"""
        one_char = fm.horizontalAdvance("一")
        w = int(self.origin_pix.width() - one_char - anchor_x)
        return max(w, self.font_size)

    def _snapshot(self):
        """保存当前状态快照到undo_history"""
        import copy
        self.undo_history.append((copy.deepcopy(self.strokes), copy.deepcopy(self.texts)))
        self.redo_stack.clear()
        self._update_undo_label()

    def undo(self, checked=False):
        if not self.undo_history:
            return
        # 当前状态存到redo
        import copy
        self.redo_stack.append((copy.deepcopy(self.strokes), copy.deepcopy(self.texts)))
        # 恢复上一个快照
        self.strokes, self.texts = self.undo_history.pop()
        self.selected_stroke_idx = -1
        self._update_undo_label()
        self.update()

    def redo(self, checked=False):
        if not self.redo_stack:
            return
        import copy
        self.undo_history.append((copy.deepcopy(self.strokes), copy.deepcopy(self.texts)))
        self.strokes, self.texts = self.redo_stack.pop()
        self.selected_stroke_idx = -1
        self._update_undo_label()
        self.update()

    def _update_undo_label(self):
        n = -len(self.redo_stack)
        self.undo_label.setText(str(n))

    # ---------- 翻译功能 ----------
    def _toggle_translate(self):
        """翻译模式开关：激活后鼠标变地球，左键点文字即翻译；右键或再点按钮退出"""
        self._translate_mode = not self._translate_mode
        try:
            import traceback
            _log_line("翻译模式 -> %s（由 %s 触发）" % (
                self._translate_mode,
                traceback.format_stack()[-2].strip().replace("\n", " ")[:160]))
        except Exception:
            pass
        self._apply_translate_visual(self._translate_mode)

    def _apply_translate_visual(self, active):
        """翻译模式的外观：地球光标 + 按钮高亮 + 工具栏保持显示"""
        if active:
            self.setCursor(self._earth_cursor())
            self.btn_translate.setStyleSheet(
                "background:#dcebff; border:2px solid #2f6fed; border-radius:6px;")
            self._idle_timer.stop()
        else:
            self.unsetCursor()
            self.btn_translate.setStyleSheet(self._btn_style)

    def _earth_cursor(self):
        """生成地球形状的鼠标光标，提示翻译模式已激活（缓存复用）"""
        if getattr(self, '_earth_cursor_cache', None) is not None:
            return self._earth_cursor_cache
        size = 26
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        # 实心地球底
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#2f6fed"))
        p.drawEllipse(2, 2, size - 4, size - 4)
        # 白色经纬线
        p.setPen(QPen(QColor(255, 255, 255, 235), 1.4))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(2, 2, size - 4, size - 4)
        p.drawLine(4, size // 2, size - 4, size // 2)
        p.drawEllipse(8, 2, 10, size - 4)
        p.drawEllipse(2, 6, size - 4, 14)
        p.end()
        self._earth_cursor_cache = QCursor(pm, size // 2, size // 2)
        return self._earth_cursor_cache

    def _translate_text(self, idx):
        """翻译第 idx 段文字：原文保留，正下方加一行英文（中英对照）。
        翻译放后台线程跑：断网、超时都不会卡住或打崩主进程；结果用窗口内提示，不弹模态框。"""
        if idx < 0 or idx >= len(self.texts):
            return
        if getattr(self, '_trans_worker', None) is not None:
            self._toast("正在翻译，请稍等…")
            return
        pt, text, tcolor, wrap_x = self.texts[idx]
        src = text.strip()
        if not src:
            return
        if not TRANS_APPID or not TRANS_SECRET:
            self._toast("还没有配置翻译密钥：右键托盘图标 → 配置密钥（语音/翻译）")
            return
        ctx = {"idx": idx, "pt": QPointF(pt.x(), pt.y()),
               "src": src, "color": QColor(tcolor), "wrap_x": wrap_x,
               "font_size": self.font_size}
        _log_line("翻译开始：%s" % src[:40])
        self._toast("正在翻译…")
        self._trans_worker = TransWorker(src, ctx)
        self._trans_thread = QThread()
        self._trans_worker.moveToThread(self._trans_thread)
        self._trans_thread.started.connect(self._trans_worker.run)
        self._trans_worker.done.connect(self._on_trans_done)
        self._trans_worker.failed.connect(self._on_trans_fail)
        self._trans_worker.done.connect(self._trans_thread.quit)
        self._trans_worker.failed.connect(self._trans_thread.quit)
        self._trans_thread.finished.connect(self._trans_cleanup)
        self._trans_thread.start()

    def _trans_cleanup(self):
        """线程收尾：把引用留着别在运行中回收（QThread 运行中被回收 Qt 会直接 abort）"""
        _log_line("翻译线程结束")
        self._trans_release_timer = QTimer(self)
        self._trans_release_timer.setSingleShot(True)
        self._trans_release_timer.timeout.connect(self._trans_release)
        self._trans_release_timer.start(300)

    def _trans_release(self):
        if self._trans_thread is not None and self._trans_thread.isRunning():
            return
        self._trans_worker = None
        self._trans_thread = None

    def _on_trans_fail(self, msg, ctx):
        _log_line("翻译失败：%s" % msg)
        self._toast(msg)

    def _on_trans_done(self, en, ctx):
        try:
            from PyQt5.QtGui import QFontMetrics
            fs = ctx.get("font_size", self.font_size)
            src = ctx["src"]
            wrap_x = ctx["wrap_x"]
            pt = ctx["pt"]
            fm = QFontMetrics(QFont("Microsoft YaHei", fs, QFont.Bold))
            max_w = self._wrap_max_width(wrap_x, fm)
            lines = self._wrap_text(src, fm, max_w)
            line_h = int(fs * 1.8)
            total_h = len(lines) * line_h
            gap = fs * 0.6
            new_y = pt.y() + total_h / 2 + line_h / 2 + gap
            self._snapshot()  # 加英文行是一次真实变化，可撤回
            self.texts.append((QPointF(pt.x(), new_y), en, ctx["color"], wrap_x))
            self.update()
            _log_line("翻译完成：%s -> %s" % (src[:20], en[:40]))
            self._toast("已翻译")
        except BaseException as e:
            _log_line("翻译结果写入失败：%r" % (e,))

    def _toast(self, msg):
        """窗口内轻提示，2.2 秒自动消失。不用 QMessageBox：模态框在某些异常路径上会把窗口顶死/崩掉。"""
        try:
            if getattr(self, '_toast_label', None) is None:
                self._toast_label = QLabel("", self)
                self._toast_label.setAlignment(Qt.AlignCenter)
                self._toast_label.setStyleSheet(
                    "background: rgba(0,0,0,0.82); color:#fff; border-radius:8px;"
                    "padding:7px 14px; font-size:14px; font-family:Microsoft YaHei;")
                self._toast_label.hide()
                self._toast_timer = QTimer(self)
                self._toast_timer.setSingleShot(True)
                self._toast_timer.timeout.connect(self._hide_toast)
            self._toast_label.setText(msg)
            self._toast_label.adjustSize()
            x = self._pix_x + (self.origin_pix.width() - self._toast_label.width()) // 2
            self._toast_label.move(max(8, x), self.toolbar_h + 8)
            self._toast_label.show()
            self._toast_label.raise_()
            self._toast_timer.start(2200)
        except Exception:
            pass

    def _hide_toast(self):
        try:
            if getattr(self, '_toast_label', None) is not None:
                self._toast_label.hide()
        except Exception:
            pass

    def _paint_hand_cached(self, p, stroke, color, width, pts):
        """已落定的手绘线条走位图缓存：整屏重绘时不用每次重算笔触（长笔画会卡）"""
        try:
            cache = self.__dict__.setdefault('_hand_cache', {})
            key = (id(stroke), len(pts), int(pts[0].x()), int(pts[0].y()),
                   int(pts[-1].x()), int(pts[-1].y()), width, color.rgba(),
                   round(p.devicePixelRatio() or 1.0, 2))
            item = cache.get(key)
            if item is None:
                pm, x, y = _render_hand_pix(color, width, pts, p.devicePixelRatio() or 1.0)
                if pm is None:
                    return
                if len(cache) > 60:
                    cache.clear()
                cache[key] = (pm, x, y)
                item = cache[key]
            p.drawPixmap(item[1], item[2], item[0])
        except Exception:
            _draw_hand_stroke(p, color, width, pts)

    def _draw_live_hand(self, p, color, width, pts):
        """实时预览用：走增量缓存算笔尖，只画落在重绘区里的那些"""
        try:
            stamps = self._live.stamps(width, pts)
        except Exception:
            self._live.clear()
            stamps = _hand_stamps(width, pts)
        if not stamps:
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        clip = None
        if abs(self._rotation) < 0.01:
            try:
                cb = p.clipBoundingRect()
                if cb.isValid() and not cb.isEmpty():
                    clip = (cb.left(), cb.top(), cb.right(), cb.bottom())
            except Exception:
                clip = None
        if clip:
            rl, rt, rr, rb = clip
            for q, r in stamps:
                qx = q.x()
                qy = q.y()
                if qx + r < rl or qx - r > rr or qy + r < rt or qy - r > rb:
                    continue
                p.drawEllipse(q, r, r)
        else:
            for q, r in stamps:
                p.drawEllipse(q, r, r)
        p.restore()

    def _baidu_translate(self, text):
        """兼容旧调用：同步版（内部已全部捕获异常）"""
        return _translate_zh2en(text)

    def wheelEvent(self, e):
        # 滚动鼠标时保持工具栏显示，不自动隐藏
        self._show_toolbar()
        self._idle_timer.start(1500)
        # 鼠标在色盘上滚动=切换颜色
        if self.btn_color.rect().contains(self.btn_color.mapFromGlobal(QCursor.pos())):
            colors = ["#000000", "#FF3B30", "#FF9500", "#FFCC00", "#34C759",
                      "#5AC8FA", "#007AFF", "#AF52DE", "#FFFFFF"]
            if not hasattr(self, '_color_idx'):
                self._color_idx = 0
            self._color_idx = (self._color_idx + (1 if e.angleDelta().y() > 0 else -1)) % len(colors)
            self.pen_color = QColor(colors[self._color_idx])
            _remember_style(color=colors[self._color_idx])
            self.btn_color.setStyleSheet(f"background:{colors[self._color_idx]}; border-radius:14px; border:2px solid #ccc;")
            self._apply_color_to_edit(self.pen_color)
            self._recolor_selected_stroke(self.pen_color)
            e.accept()
            return
        if e.angleDelta().y() > 0:
            self.undo()
        else:
            self.redo()
        e.accept()

    def _change_hotkey(self):
        self._capturing_hotkey = True
        self.setWindowTitle("快捷键")
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(self, "设置快捷键",
                                "请现在按下新的快捷键组合（如 Ctrl+Shift+A）\n\n"
                                "按完后自动保存，重启程序后生效。")
        self.activateWindow()
        self.setFocus()

    def closeEvent(self, e):
        # 关窗之前先收干净录音线程：QThread 若在运行中被回收，Qt 会直接 abort（无 Python 报错）
        try:
            if getattr(self, 'voice_thread', None) is not None and self.voice_thread.isRunning():
                if getattr(self, 'voice_worker', None):
                    self.voice_worker.stop_event.set()
                self.voice_thread.quit()
                self.voice_thread.wait(2000)
        except RuntimeError:
            pass
        # 翻译线程同理：等它退出再关窗，避免运行中被回收导致硬崩
        try:
            if getattr(self, '_trans_thread', None) is not None and self._trans_thread.isRunning():
                self._trans_thread.quit()
                self._trans_thread.wait(7000)   # 请求超时 6 秒，最多等它自然结束
        except RuntimeError:
            pass
        super().closeEvent(e)

    def cancel(self):
        self.close()

    def _flip_horizontal(self):
        """水平镜像：图片左右翻转，线条与文字位置一起翻转（文字保持正向可读、折行不变）。"""
        self._commit_open_text_edit()
        w = self.origin_pix.width()
        if w <= 1:
            return
        img = self.origin_pix.toImage()
        dpr = img.devicePixelRatio()
        mirrored = img.mirrored(True, False)
        mirrored.setDevicePixelRatio(dpr)
        self.origin_pix = QPixmap.fromImage(mirrored)
        if getattr(self, "_original_pix", None) is not None:
            oi = self._original_pix.toImage()
            od = oi.devicePixelRatio()
            om = oi.mirrored(True, False)
            om.setDevicePixelRatio(od)
            self._original_pix = QPixmap.fromImage(om)
        # 线条坐标翻转
        flipped_strokes = []
        for color, width_, pts, hand in [_stroke_parts(s) for s in self.strokes]:
            flipped_strokes.append((color, width_, [QPointF(w - p.x(), p.y()) for p in pts], hand))
        self.strokes = flipped_strokes
        if self.current_stroke:
            color, width_, pts, hand = _stroke_parts(self.current_stroke)
            self.current_stroke = (color, width_, [QPointF(w - p.x(), p.y()) for p in pts], hand)
        # 文字：整块镜像，字号与折行不变，字形保持正向
        from PyQt5.QtGui import QFontMetrics
        fm = QFontMetrics(QFont("Microsoft YaHei", self.font_size, QFont.Bold))
        new_texts = []
        for pt, text, tcolor, wrap_x in self.texts:
            max_w = self._wrap_max_width(wrap_x, fm)
            lines = self._wrap_text(text, fm, max_w)
            block_w = max([fm.horizontalAdvance(l) for l in lines] or [0])
            new_pt = QPointF(w - pt.x() - block_w, pt.y())
            new_texts.append((new_pt, text, tcolor, wrap_x))
        self.texts = new_texts
        self.selected_stroke_idx = -1
        self.dragging_text_idx = -1
        self.dragging_stroke_idx = -1
        self.update()
        _log_line("已水平镜像")

    def _compose_final(self):
        """把图片 + 线条 + 文字（含旋转）合成一张成品图。
        尺寸用「图片+文字」的整体外接框，保证旋转后伸出图片外的文字也完整保留。"""
        import math
        w = self.origin_pix.width()
        h = self.origin_pix.height()
        a = math.radians(self._rotation)
        left, top, right, bottom = self._rotation_content_bbox()
        cw = max(1, int(right - left))
        ch = max(1, int(bottom - top))
        final = QPixmap(cw, ch)
        # 底色用白色：旋转后外接框的四个角本来就是空的，
        # 留透明在微信/看图工具里会显示成黑块，看着像"截坏了"
        final.fill(QColor(255, 255, 255))
        p = QPainter(final)
        p.setRenderHint(QPainter.Antialiasing)
        # 旋转中心（图片中心）在这张成品图里的像素坐标：内容框左上角就是像素 0,0，
        # 相对坐标为 0 的位置在 (0-left, 0-top)
        ccx = -left
        ccy = -top
        # 旋转绘制图片和线条
        p.translate(ccx, ccy)
        p.rotate(self._rotation)
        p.translate(-w / 2, -h / 2)
        p.drawPixmap(0, 0, self.origin_pix)
        for color, width, pts, hand in [_stroke_parts(s) for s in self.strokes]:
            if len(pts) < 2:
                continue
            if hand:
                _draw_hand_stroke(p, color, width, pts)
                continue
            p.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            path = QPainterPath()
            path.moveTo(QPointF(pts[0].x(), pts[0].y()))
            for pt in pts[1:]:
                path.lineTo(QPointF(pt.x(), pt.y()))
            p.drawPath(path)
        # 文字不旋转，以内容框中心为锚点绘制
        p.resetTransform()
        p.translate(ccx, ccy)
        p.setFont(QFont("Microsoft YaHei", self.font_size, QFont.Bold))
        fm = p.fontMetrics()
        line_h = int(self.font_size * 1.8)
        for pt, text, tcolor, wrap_x in self.texts:
            # 把图片内坐标转成旋转后窗口坐标
            dx = pt.x() - w / 2
            dy = pt.y() - h / 2
            rx = dx * math.cos(a) - dy * math.sin(a)
            ry = dx * math.sin(a) + dy * math.cos(a)
            p.setPen(QPen(tcolor))
            max_w = self._wrap_max_width(wrap_x, fm)
            lines = self._wrap_text(text, fm, max_w)
            total_h = len(lines) * line_h
            start_y = -total_h / 2 + self.font_size
            for i, line in enumerate(lines):
                p.drawText(int(rx), int(start_y + i * line_h + ry), line)
        p.end()
        return final

    def _save_image(self):
        """另存为图片文件（PNG/JPG），保存后窗口不关闭，可继续标注。"""
        from PyQt5.QtWidgets import QFileDialog
        import datetime
        # 输入框还开着时先提交，保证保存的图和屏幕上看到的一致（字不丢）
        self._commit_open_text_edit()
        default_name = "截图_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S") + ".png"
        default_dir = str(BASE_DIR / "截图保存")
        try:
            os.makedirs(default_dir, exist_ok=True)
        except Exception:
            default_dir = str(BASE_DIR)
        path, _f = QFileDialog.getSaveFileName(
            self, "保存图片", os.path.join(default_dir, default_name),
            "PNG 图片 (*.png);;JPEG 图片 (*.jpg);;所有文件 (*)")
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".png"
        final = self._compose_final()
        ok = final.save(path)
        if ok:
            _log_line("保存图片: %s" % path)
            QMessageBox.information(self, "已保存", "图片已保存到：\n" + path)
        else:
            QMessageBox.warning(self, "保存失败", "图片保存失败，请换一个路径或格式重试。")

    def finish(self):
        # 还开着的文字输入框必须先提交，否则点勾时这段字会丢（没点画布空白就直接点勾的常见路径）
        self._commit_open_text_edit()
        final = self._compose_final()
        QApplication.clipboard().setPixmap(final)
        self.close()

    def paintEvent(self, e):
        # 拖动整个窗口期间：画面上没有任何变化，直接贴拖动开始时抓好的位图
        if getattr(self, '_win_drag_pm', None) is not None and not self._win_drag_pm.isNull():
            p = QPainter(self)
            p.drawPixmap(0, 0, self._win_drag_pm)
            p.end()
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # 旋转中心
        cx = self._pix_x + self.origin_pix.width() / 2
        cy = self._pix_y + self.origin_pix.height() / 2

        # 旋转画图片+线条+文字
        p.save()
        p.translate(cx, cy)
        p.rotate(self._rotation)
        p.translate(-self.origin_pix.width() / 2, -self.origin_pix.height() / 2)

        p.drawPixmap(0, 0, self.origin_pix)
        p.setClipRect(0, 0, self.origin_pix.width(), self.origin_pix.height())

        for i, (color, width, pts, hand) in enumerate([_stroke_parts(s) for s in self.strokes]):
            if len(pts) < 2:
                continue
            if hand:
                if (i == self.dragging_stroke_idx and getattr(self, '_drag_pm', None)
                        and getattr(self, '_stroke_orig_pts', None)):
                    pm, bx, by = self._drag_pm
                    dx = pts[0].x() - self._stroke_orig_pts[0].x()
                    dy = pts[0].y() - self._stroke_orig_pts[0].y()
                    p.drawPixmap(int(bx + dx), int(by + dy), pm)
                    continue
                if i == self.selected_stroke_idx and self.dragging_stroke_idx != i:
                    self._paint_hand_cached(p, self.strokes[i], QColor(0, 150, 255, 130), width + 6, pts)
                self._paint_hand_cached(p, self.strokes[i], color, width, pts)
                continue
            pen = QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            path = QPainterPath()
            path.moveTo(pts[0])
            for pt in pts[1:]:
                path.lineTo(pt)
            if i == self.selected_stroke_idx:
                # 选中提示：下方垫一层半透明蓝色光晕
                p.setPen(QPen(QColor(0, 150, 255, 130), width + 6,
                              Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(path)
            p.setPen(pen)
            p.drawPath(path)

        if self.current_stroke:
            color, width, pts, hand = _stroke_parts(self.current_stroke)
            if len(pts) >= 2 and (self._hand or hand):
                # 预览直接用手绘笔触画，拖动过程就是最终效果
                self._draw_live_hand(p, color, width, pts)
            elif len(pts) >= 2:
                pen = QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                p.setPen(pen)
                path = QPainterPath()
                path.moveTo(pts[0])
                for pt in pts[1:]:
                    path.lineTo(pt)
                p.drawPath(path)

        # 边框跟着旋转
        p.setPen(QPen(QColor(180, 180, 180), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(0, 0, self.origin_pix.width(), self.origin_pix.height())
        p.restore()

        # 文字永远正的：在旋转坐标系外画，坐标做旋转变换
        import math
        cx = self._pix_x + self.origin_pix.width() / 2
        cy = self._pix_y + self.origin_pix.height() / 2
        a = math.radians(self._rotation)
        p.setFont(QFont("Microsoft YaHei", self.font_size, QFont.Bold))
        max_w = int(self.origin_pix.width() * 0.75)
        fm = p.fontMetrics()
        line_h = int(self.font_size * 1.8)
        for ti, (pt, text, tcolor, wrap_x) in enumerate(self.texts):
            # 正在编辑的文字跳过不画（输入框会显示）
            if hasattr(self, '_text_edit') and self._text_edit and self._text_edit._edit_idx == ti:
                continue
            dx = pt.x() - self.origin_pix.width() / 2
            dy = pt.y() - self.origin_pix.height() / 2
            rx = dx * math.cos(a) - dy * math.sin(a)
            ry = dx * math.sin(a) + dy * math.cos(a)
            wx = cx + rx
            wy = cy + ry
            p.setPen(QPen(tcolor))
            max_w = self._wrap_max_width(wrap_x, fm)
            lines = self._wrap_text(text, fm, max_w)
            total_h = len(lines) * line_h
            # 以文字左边缘垂直中心为锚点，左对齐
            start_y = wy - total_h / 2 + self.font_size
            for i, line in enumerate(lines):
                p.drawText(int(wx), int(start_y + i * line_h), line)

        # 胶囊工具栏 + 上方凸起把手（一体成型）
        tb_a = getattr(self, '_tb_alpha', 1.0)
        if not getattr(self, '_toolbar_hidden', False) and tb_a > 0.02:
            p.setOpacity(max(0.0, min(1.0, tb_a)))
            g = self._capsule_rect()
            path = QPainterPath()
            path.addRoundedRect(g, g.height() / 2, g.height() / 2)
            # 凸起：两侧斜边收口，顶部微圆角，底部伸进胶囊内部融合
            cx = g.center().x()
            bw, bh, slope = 72, self._bump_h, 11
            x1, x2, top = cx - bw / 2, cx + bw / 2, g.top()
            bump = QPainterPath()
            bump.moveTo(x1 - slope, top + 5)
            bump.lineTo(x1, top - bh + 5)
            bump.quadTo(x1, top - bh, x1 + 6, top - bh)
            bump.lineTo(x2 - 6, top - bh)
            bump.quadTo(x2, top - bh, x2, top - bh + 5)
            bump.lineTo(x2 + slope, top + 5)
            bump.lineTo(x2 + slope, top + 10)
            bump.lineTo(x1 - slope, top + 10)
            bump.closeSubpath()
            path = path.united(bump)
            p.setPen(QPen(QColor(222, 222, 222), 1))
            p.setBrush(QColor(255, 255, 255, 245))
            p.drawPath(path)
            p.setOpacity(1.0)

    def _screen_to_image(self, sx, sy):
        """窗口坐标 -> 旋转后图片内坐标"""
        import math
        cx = self._pix_x + self.origin_pix.width() / 2
        cy = self._pix_y + self.origin_pix.height() / 2
        dx = sx - cx
        dy = sy - cy
        a = math.radians(-self._rotation)
        rx = dx * math.cos(a) - dy * math.sin(a)
        ry = dx * math.sin(a) + dy * math.cos(a)
        return QPointF(rx + self.origin_pix.width() / 2,
                       ry + self.origin_pix.height() / 2)

    def _do_right_switch(self):
        """右键单击延迟到时间后执行颜色切换"""
        if not self._right_pending:
            return
        kind, idx = self._right_pending
        self._right_pending = None
        if kind == 'text':
            pt, text, tcolor, wrap_x = self.texts[idx]
            ci = self.color_list.index(tcolor.name().upper()) if tcolor.name().upper() in self.color_list else 0
            ci = (ci + 1) % len(self.color_list)
            new_color = QColor(self.color_list[ci])
            self.texts[idx] = (pt, text, new_color, wrap_x)
            self.pen_color = new_color
            self._color_idx = ci
            _remember_style(color=new_color)
        elif kind == 'stroke':
            color, width, pts, hand = _stroke_parts(self.strokes[idx])
            ci = self.color_list.index(color.name().upper()) if color.name().upper() in self.color_list else 0
            ci = (ci + 1) % len(self.color_list)
            new_color = QColor(self.color_list[ci])
            self.strokes[idx] = (new_color, width, pts, hand)
            self.pen_color = new_color
            self._color_idx = ci
            _remember_style(color=new_color)
        self._update_color_btn()
        self.update()

    def _point_to_line_dist(self, p, a, b):
        """点到线段的最短距离"""
        import math
        dx = b.x() - a.x()
        dy = b.y() - a.y()
        if dx == 0 and dy == 0:
            return math.hypot(p.x() - a.x(), p.y() - a.y())
        t = ((p.x() - a.x()) * dx + (p.y() - a.y()) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, t))
        px = a.x() + t * dx
        py = a.y() + t * dy
        return math.hypot(p.x() - px, p.y() - py)

    def _stroke_at(self, pt, margin=4):
        """命中哪条已画线条（后画的优先），返回索引，未命中为 -1"""
        import math
        for idx in range(len(self.strokes) - 1, -1, -1):
            color, width, pts, hand = _stroke_parts(self.strokes[idx])
            if not pts:
                continue
            tol = width / 2 + margin
            if len(pts) == 1:
                if math.hypot(pt.x() - pts[0].x(), pt.y() - pts[0].y()) <= tol:
                    return idx
                continue
            for j in range(len(pts) - 1):
                if self._point_to_line_dist(pt, pts[j], pts[j + 1]) <= tol:
                    return idx
        return -1

    def _text_window_rect(self, pt, text, anchor_x=None):
        """返回文字在窗口坐标中的实际渲染包围盒 (x0, y0, x1, y1)，与 paintEvent 渲染完全对齐。

        文字以 (wx, wy) 为锚点，wy 是垂直中心；每行基线 = wy - total_h/2 + font_size + i*line_h。
        命中判断必须用这里算出的真实像素范围（ascent/descent），而不是粗略的 total_h/2，
        否则文字顶部/边界会超出命中矩形，导致点在文字上却变成画线。
        """
        import math
        from PyQt5.QtGui import QFontMetrics
        fm = QFontMetrics(QFont("Microsoft YaHei", self.font_size, QFont.Bold))
        line_h = int(self.font_size * 1.8)
        if anchor_x is None:
            anchor_x = pt.x()
        max_w = self._wrap_max_width(anchor_x, fm)
        lines = self._wrap_text(text, fm, max_w)
        max_line_w = max((fm.horizontalAdvance(l) for l in lines), default=0)
        total_h = len(lines) * line_h
        cx = self._pix_x + self.origin_pix.width() / 2
        cy = self._pix_y + self.origin_pix.height() / 2
        dx = pt.x() - self.origin_pix.width() / 2
        dy = pt.y() - self.origin_pix.height() / 2
        a = math.radians(self._rotation)
        rx = dx * math.cos(a) - dy * math.sin(a)
        ry = dx * math.sin(a) + dy * math.cos(a)
        wx = cx + rx
        wy = cy + ry
        # 与 paintEvent 一致：每行基线 = wy - total_h/2 + font_size + i*line_h
        start_y = wy - total_h / 2 + self.font_size
        top = start_y - fm.ascent()
        bottom = start_y + (len(lines) - 1) * line_h + fm.descent()
        return (wx, top, wx + max_line_w, bottom)

    def _clamp_text_pt_in_window(self, pt, text, wrap_x):
        """把文字锚点收进当前窗口：返回调整后的 QPointF（图片坐标），保证文字渲染框完整在窗口内。
        窗口尺寸固定（图片四周常驻拖字余量），所以字拖到头时是停住而不是去改窗口大小。"""
        import math
        x, y = pt.x(), pt.y()
        a = math.radians(self._rotation)
        c, s = math.cos(a), math.sin(a)
        for _ in range(3):
            x0, y0, x1, y1 = self._text_window_rect(QPointF(x, y), text, wrap_x)
            sx = sy = 0.0
            if x0 < 1:
                sx = 1 - x0
            elif x1 > self.width() - 1:
                sx = (self.width() - 1) - x1
            if y0 < 1:
                sy = 1 - y0
            elif y1 > self.height() - 1:
                sy = (self.height() - 1) - y1
            if abs(sx) < 0.01 and abs(sy) < 0.01:
                break
            # 窗口坐标的位移量，用旋转矩阵的逆变换换回图片坐标
            x += sx * c + sy * s
            y += -sx * s + sy * c
        return QPointF(x, y)

    def _rotation_content_bbox(self):
        """旋转后「图片 + 文字」整体的外接框，坐标相对图片中心。
        文字是正着画的、以旋转后的锚点为左边缘向右延伸，所以 90° 旋转后
        会伸出图片本身的外接矩形 —— 必须把它算进来，否则窗口太小、字被切掉。
        返回 (left, top, right, bottom)。"""
        import math
        from PyQt5.QtGui import QFontMetrics
        w = self.origin_pix.width()
        h = self.origin_pix.height()
        a = math.radians(self._rotation % 360)
        bw = abs(w * math.cos(a)) + abs(h * math.sin(a))
        bh = abs(w * math.sin(a)) + abs(h * math.cos(a))
        left, right = -bw / 2.0, bw / 2.0
        top, bottom = -bh / 2.0, bh / 2.0
        try:
            fm = QFontMetrics(QFont("Microsoft YaHei", self.font_size, QFont.Bold))
            line_h = int(self.font_size * 1.8)
            for (pt, text, tcolor, wrap_x) in self.texts:
                if not text:
                    continue
                max_w = self._wrap_max_width(wrap_x, fm)
                lines = self._wrap_text(text, fm, max_w) or [text]
                # 与 _text_window_rect 用同一套度量：水平用 horizontalAdvance，
                # 垂直按实际 ascent/descent 算（17pt 字号的 ascent 有 30px，比 font_size 大）
                tw = max([fm.horizontalAdvance(ln) for ln in lines] or [self.font_size])
                total_h = len(lines) * line_h
                dx = pt.x() - w / 2.0
                dy = pt.y() - h / 2.0
                rx = dx * math.cos(a) - dy * math.sin(a)
                ry = dx * math.sin(a) + dy * math.cos(a)
                top_y = ry - total_h / 2.0 + self.font_size - fm.ascent()
                bot_y = ry - total_h / 2.0 + self.font_size + (len(lines) - 1) * line_h + fm.descent()
                # 四面各留几像素余量（抗锯齿），避免"差几像素"被窗口裁掉
                left = min(left, rx - 4)
                right = max(right, rx + tw + 8)
                top = min(top, top_y - 4)
                bottom = max(bottom, bot_y + 4)
        except Exception:
            pass
        return left, top, right, bottom

    def _apply_content_layout(self, keep_image_global=False, keep_toolbar_global=False, expand=None):
        """按「旋转后的图片 + 四周常驻拖字余量 M」重排窗口。
        窗口尺寸只跟图片尺寸/旋转有关，跟文字当前被拖到哪无关 —— 拖字、松手都不再改窗口大小，
        所以不会有"扩窗那一下"的白闪（resize 完到重画完之间系统会先露一帧白），也不会晃。
        - keep_image_global：图片在屏幕上的位置钉死。
        - keep_toolbar_global：工具栏（动作条）钉死在屏幕上（拖字过程中一动不动）。
        - expand：保留参数只为兼容旧调用，余量现在已经常驻，不再需要临时扩。"""
        w = self.origin_pix.width()
        h = self.origin_pix.height()
        import math as _math
        M = self._TEXT_DRAG_MARGIN
        a_rot = _math.radians(self._rotation % 360)
        bw = abs(w * _math.cos(a_rot)) + abs(h * _math.sin(a_rot))
        bh = abs(w * _math.sin(a_rot)) + abs(h * _math.cos(a_rot))
        # 内容框 = 旋转后图片的外接框 + 四周 M 余量（文字最多被拖出图片边缘 M 像素）
        left, right = -bw / 2.0 - M, bw / 2.0 + M
        top, bottom = -bh / 2.0 - M, bh / 2.0 + M
        cw = right - left
        ch = bottom - top
        pad = getattr(self, '_pad', 6)
        tbw = self.toolbar.width()
        tbh = self.toolbar.height()
        # 图片当前屏幕位置（作为锚点）。坐标全用整数，重排多少次都不会累积取整漂移
        pg = self.mapToGlobal(QPoint(int(round(self._pix_x)), int(round(self._pix_y))))
        icx = pg.x() + w / 2.0
        icy = pg.y() + h / 2.0
        # 内容框（旋转后的图片+余量）屏幕范围
        cl, cr = icx + left, icx + right
        ct, cb = icy + top, icy + bottom
        # 工具栏屏幕范围：拖字过程中钉在拖动开始时的位置；否则居中于图片、贴图片上边缘上方 48px
        tb_anchor = getattr(self, '_tb_g', None) if keep_toolbar_global else None
        if tb_anchor is None:
            tb_x = icx - tbw / 2.0
            tb_y = icy - bh / 2.0 - 48
        else:
            tb_x, tb_y = float(tb_anchor.x()), float(tb_anchor.y())
        top_margin = 20
        x0 = min(cl, tb_x) - pad
        y0 = min(ct, tb_y) - top_margin
        x1 = max(cr, tb_x + tbw) + pad
        y1 = max(cb, tb_y + tbh) + pad
        win_w = max(int(round(x1 - x0)), tbw + 16)
        win_h = max(int(round(y1 - y0)), tbh + 8 + pad)
        x0i, y0i = int(round(x0)), int(round(y0))
        pix_x = int(round(pg.x() - x0i))
        pix_y = int(round(pg.y() - y0i))
        tb_local = QPointF(tb_x - x0i, tb_y - y0i)
        # 几何完全没变：直接返回，别再 setFixedSize/move/整窗重绘
        cur_tb = getattr(self, '_tb_local', None)
        if (self.x() == x0i and self.y() == y0i
                and self.width() == win_w and self.height() == win_h
                and getattr(self, '_pix_x', None) == pix_x and getattr(self, '_pix_y', None) == pix_y
                and cur_tb is not None
                and abs(cur_tb.x() - tb_local.x()) < 0.5 and abs(cur_tb.y() - tb_local.y()) < 0.5):
            self._last_bbox = (left, top, right, bottom)
            return
        self._in_layout = True
        self.setFixedSize(win_w, win_h)
        self._pix_x = pix_x
        self._pix_y = pix_y
        self._content_left = cl - x0i
        self._content_top = ct - y0i
        self._tb_local = tb_local
        self.move(x0i, y0i)
        self._layout_toolbar()
        self._in_layout = False
        self._last_bbox = (left, top, right, bottom)
        # 记下工具栏当前的屏幕位置，下一次重排用它当锚点
        self._tb_g = self.toolbar.mapToGlobal(QPoint(0, 0))
        # 改完窗口尺寸马上同步重绘一帧，别让系统先拿空白底顶上
        try:
            self.repaint()
        except Exception:
            pass

    def _max_text_extent(self):
        """所有文字里最大的（宽, 高），和 _rotation_content_bbox 同一套字体度量"""
        from PyQt5.QtGui import QFontMetrics
        line_h = int(self.font_size * 1.8)
        max_tw, max_th = 0, 0
        try:
            fm = QFontMetrics(QFont("Microsoft YaHei", self.font_size, QFont.Bold))
            for (pt, text, tcolor, wrap_x) in self.texts:
                if not text:
                    continue
                max_w = self._wrap_max_width(wrap_x, fm)
                lines = self._wrap_text(text, fm, max_w) or [text]
                tw = max([fm.horizontalAdvance(ln) for ln in lines] or [self.font_size])
                th = max(len(lines), 1) * line_h
                max_tw = max(max_tw, tw)
                max_th = max(max_th, th)
        except Exception:
            pass
        return max_tw, max_th

    def _expand_window_for_text_drag(self):
        """拖字时不再改窗口大小 —— 窗口一开始就预留了四周常驻余量（_TEXT_DRAG_MARGIN）。
        保留这个入口只作兜底：真越界了也只是走一次同样的布局（几何不变，直接返回）。"""
        self._text_drag_expanded = True
        try:
            self._apply_content_layout(keep_image_global=True, keep_toolbar_global=True)
        except Exception:
            self._text_drag_expanded = False
            raise

    def _adjust_for_rotation(self):
        """旋转后重新计算窗口大小和图片位置：窗口要装得下旋转后的图片和所有文字，
        工具栏始终对齐旋转后内容的上边缘。"""
        if int(self._rotation) % 360 == 0:
            # 转回正位：恢复标准边距
            self._pad = self._NORMAL_PAD
        else:
            self._pad = 6
        # 旋转后重新按内容摆放工具栏，不继承上一轮的屏幕位置
        self._tb_g = None
        self._tb_local = None
        self._apply_content_layout()
        # 以旋转按钮为基点：旋转后让旋转按钮全局位置保持不变，
        # 工具栏和图片随窗口一起调整到以按钮为锚点的位置
        if hasattr(self, '_pre_btn_global'):
            cur = self.btn_rotate.mapToGlobal(QPoint(0, 0))
            dx = self._pre_btn_global.x() - cur.x()
            dy = self._pre_btn_global.y() - cur.y()
            self.move(self.x() + dx, self.y() + dy)
            self._tb_g = self.toolbar.mapToGlobal(QPoint(0, 0))
        # 旋转后，原先被拖出过图片的文字可能落到窗口余量之外：收回到窗口内（窗口不再被文字撑大）
        for i, (pt, text, tcolor, wrap_x) in enumerate(self.texts):
            cpt = self._clamp_text_pt_in_window(pt, text, wrap_x)
            if abs(cpt.x() - pt.x()) > 0.01 or abs(cpt.y() - pt.y()) > 0.01:
                self.texts[i] = (cpt, text, tcolor, wrap_x)

    def _fit_content_to_window(self, keep_image_global=True, force=False):
        """文字被拖到图片外/窗口外时，把窗口涨大到装得下它。
        拖动过程中只涨不缩（反复伸缩会抖），松手时 force=True 再收紧成刚好贴边。"""
        if force:
            self._apply_content_layout(keep_image_global, keep_toolbar_global=True)
            return
        bb = self._rotation_content_bbox()
        last = getattr(self, '_last_bbox', None)
        if last is None or any(abs(a - b) > 0.5 for a, b in zip(bb, last)):
            self._apply_content_layout(keep_image_global, keep_toolbar_global=True)

    def _global_to_image(self, gpos):
        """屏幕坐标 -> 图片内坐标（走全局坐标，窗口被重排后不会算歪）"""
        o = self.mapToGlobal(QPoint(0, 0))
        return self._screen_to_image(gpos.x() - o.x(), gpos.y() - o.y())

    def mousePressEvent(self, e):
        import math
        self._click_cand = -1
        # 点画布时把键盘焦点收回本窗口，保证选中线条后 Delete 键立刻可用
        if getattr(self, '_text_edit', None) is None:
            self.setFocus()
        # 翻译模式：右键退出；左键点文字即翻译（画线/拖动文字让路）
        if self._translate_mode:
            if e.button() == Qt.RightButton:
                self._toggle_translate()
                return
            if e.button() == Qt.LeftButton:
                pt_inner_t = self._screen_to_image(e.x(), e.y())
                for i, (pt, text, tcolor, wrap_x) in enumerate(self.texts):
                    x0, y0, x1, y1 = self._text_window_rect(pt, text, wrap_x)
                    if x0 - 6 <= e.x() <= x1 + 6 and y0 - 6 <= e.y() <= y1 + 6:
                        self._translate_text(i)
                        # 翻译完继续保持翻译模式：光标、按钮高亮、工具栏都不动
                        self._translate_mode = True
                        self._apply_translate_visual(True)
                        _log_line("翻译完成 idx=%d，强制保持翻译模式（当前 mode=%s）" % (i, self._translate_mode))
                        return
                return  # 点空白：保持翻译模式
        # 中键长按拖动窗口
        if e.button() == Qt.MiddleButton:
            self._win_drag_pm = None
            self._win_drag_pm = self._window_snapshot()
            self._drag_pos = e.globalPos() - self.frameGeometry().topLeft()
            self._native_moving = False
            self._drag_guard.start()
            return
        # 凸起把手：左键按住拖动整张图（移动窗口）
        if e.button() == Qt.LeftButton and self._bump_rect().contains(QPointF(e.pos())):
            self._start_window_drag(e)
            self.setCursor(Qt.ClosedHandCursor)
            return
        # 右键：吸取/切换已有文字/线条的颜色和笔宽
        if e.button() == Qt.RightButton:
            pt_inner = self._screen_to_image(e.x(), e.y())
            is_dbl = e.type() == QEvent.MouseButtonDblClick
            # 检测命中的是文字还是线条
            hit = None  # ('text', idx) or ('stroke', ci)
            hit_color = None
            hit_width = None
            for i, (pt, text, tcolor, wrap_x) in enumerate(self.texts):
                x0, y0, x1, y1 = self._text_window_rect(pt, text, wrap_x)
                M = 6
                if x0 - M <= e.x() <= x1 + M and y0 - M <= e.y() <= y1 + M:
                    hit = ('text', i)
                    hit_color = tcolor
                    break
            if not hit:
                for ci, (color, width, pts, hand) in enumerate([_stroke_parts(s) for s in self.strokes]):
                    for j in range(len(pts) - 1):
                        dist = self._point_to_line_dist(pt_inner, pts[j], pts[j + 1])
                        if dist < width / 2 + 3:
                            hit = ('stroke', ci)
                            hit_color = color
                            hit_width = width
                            break
                    if hit: break
            if not hit:
                self._right_timer.stop()
                self._right_pending = None
                return
            if is_dbl:
                # 双击：删除该线条或文字，计入撤销
                self._right_timer.stop()
                self._right_pending = None
                self._snapshot()
                kind, idx = hit
                if kind == 'text':
                    del self.texts[idx]
                elif kind == 'stroke':
                    del self.strokes[idx]
                    if self.selected_stroke_idx == idx:
                        self.selected_stroke_idx = -1
                    elif self.selected_stroke_idx > idx:
                        self.selected_stroke_idx -= 1
                self.update()
            else:
                # 单击：延迟250ms切换，等待可能的双击
                self._right_pending = hit
                self._right_timer.start(250)
            return
        # 有输入框时，点外面就结束输入
        if hasattr(self, '_text_edit') and self._text_edit and not self._text_edit.underMouse():
            self._on_text_editing_finished()
            return
        # 语音模式优先：点击画面开始录音
        if getattr(self, '_voice_mode', False):
            pt_inner = self._screen_to_image(e.x(), e.y())
            self._start_recording(pt_inner)
            return
        # 文字拖拽检测
        pt_inner = self._screen_to_image(e.x(), e.y())
        HIT_MARGIN = 6
        for i, (pt, text, tcolor, wrap_x) in enumerate(self.texts):
            # 用与渲染完全一致的包围盒做命中判断，避免旋转后文字顶部/边界错位
            x0, y0, x1, y1 = self._text_window_rect(pt, text, wrap_x)
            if x0 - HIT_MARGIN <= e.x() <= x1 + HIT_MARGIN and y0 - HIT_MARGIN <= e.y() <= y1 + HIT_MARGIN:
                if self.selected_stroke_idx >= 0:
                    self.selected_stroke_idx = -1
                    self.update()
                # 左键双击 = 编辑文字
                if e.type() == QEvent.MouseButtonDblClick and e.button() == Qt.LeftButton:
                    # 进入编辑不记录撤销，编辑结束时若内容有实质变化才记录
                    self._show_text_editor(pt, existing_text=text, existing_idx=i, existing_color=tcolor)
                    return
                self.dragging_text_idx = i
                self._drag_offset = pt_inner - pt
                self._drag_start_pt = QPointF(pt.x(), pt.y())
                # 记下拖动开始时动作条的位置：整个拖字过程它必须一动不动
                self._tb_g = self.toolbar.mapToGlobal(QPoint(0, 0))
                import copy
                self._drag_before_snapshot = (copy.deepcopy(self.strokes), copy.deepcopy(self.texts))
                return
        if e.y() < self._tb_strip_bottom():
            # 工具栏已淡出时，先在原地唤起它，别把这一次点击当成拖窗口吞掉
            if getattr(self, '_toolbar_hidden', False) or getattr(self, '_tb_alpha', 1.0) < 0.9:
                self._show_toolbar()
                self._suppress_drag = True
                return
            self._start_window_drag(e)
            return
        if getattr(self, '_text_mode', False):
            self._text_mode = False
            self.setCursor(QCursor(Qt.ArrowCursor))
            self._show_text_editor(pt_inner)
            return
        # 线条操作：已选中的线条 → 按住即拖动；没选中的线条 → 按下照常画线，
        # 只点一下不拖 → 松手时把它选中（点亮），之后按它才是拖动。
        hit_stroke = self._stroke_at(pt_inner)
        if hit_stroke >= 0 and hit_stroke == self.selected_stroke_idx:
            self._begin_stroke_drag(hit_stroke, pt_inner)
            return
        self._click_cand = hit_stroke
        if hit_stroke < 0 and self.selected_stroke_idx >= 0:
            self.selected_stroke_idx = -1
            self.update()
        self.current_stroke = (self.pen_color, self.pen_width, [pt_inner], self._hand)
        self._live.clear()

    def _begin_stroke_drag(self, idx, at):
        """进入线条拖动（只有已选中的线条才会走到这里）"""
        import copy
        self.selected_stroke_idx = idx
        self.dragging_stroke_idx = idx
        self._stroke_drag_start = at
        self._stroke_orig_pts = [QPointF(p.x(), p.y()) for p in self.strokes[idx][2]]
        self._stroke_before_snapshot = (copy.deepcopy(self.strokes), copy.deepcopy(self.texts))
        # 手绘线条先在拖动开始时渲染一次，拖动中只做平移位图，避免每帧重算笔触（长线拖动会卡）
        self._drag_pm = None
        try:
            c0, w0, pts0, hand0 = _stroke_parts(self.strokes[idx])
            if hand0 and len(pts0) >= 2:
                self._drag_pm = _render_hand_pix(c0, w0, pts0, self.devicePixelRatioF())
        except Exception:
            self._drag_pm = None
        self.setCursor(Qt.SizeAllCursor)
        self.update()

    def mouseMoveEvent(self, e):
        if getattr(self, '_toolbar_hidden', False):
            self._show_toolbar()
        # 悬停：凸起把手显示抓手；已有线条显示移动光标
        if self._translate_mode:
            # 翻译模式优先：光标始终是地球（否则一移动就被下面的逻辑改成箭头）
            self.setCursor(self._earth_cursor())
        elif e.buttons() & (Qt.LeftButton | Qt.MiddleButton):
            if hasattr(self, '_drag_pos') and self._bump_rect().contains(QPointF(e.pos())):
                self.setCursor(Qt.ClosedHandCursor)
            elif self.dragging_stroke_idx >= 0:
                self.setCursor(Qt.SizeAllCursor)
        else:
            if (self._bump_rect().contains(QPointF(e.pos()))
                    and not getattr(self, '_text_mode', False)
                    and not getattr(self, '_voice_mode', False)):
                self.setCursor(Qt.OpenHandCursor)
            elif (not getattr(self, '_text_mode', False)
                  and not getattr(self, '_voice_mode', False)
                  and e.y() > self._tb_strip_bottom()
                  and self._stroke_at(self._screen_to_image(e.x(), e.y())) >= 0):
                self.setCursor(Qt.SizeAllCursor)
            else:
                self.unsetCursor()
        # 语音录音 / 翻译模式下不自动隐藏工具栏
        if self._translate_mode or getattr(self, '_voice_mode', False):
            self._idle_timer.stop()
        elif e.y() > self._tb_strip_bottom():
            self._idle_timer.start(1500)
        else:
            self._idle_timer.stop()
        if hasattr(self, '_drag_pos') and (e.buttons() & Qt.LeftButton or e.buttons() & Qt.MiddleButton):
            if getattr(self, '_native_moving', False):
                # 系统正在原生拖窗，这里再算一遍位置会和系统抢，造成抖动
                return
            self.move(e.globalPos() - self._drag_pos)
            # 整窗拖动后，工具栏的"钉住位置"要跟着更新，否则下次重排会把它拽回去
            self._tb_g = self.toolbar.mapToGlobal(QPoint(0, 0))
            return
        pt_inner = self._screen_to_image(e.x(), e.y())
        if self.dragging_stroke_idx >= 0:
            delta = pt_inner - self._stroke_drag_start
            color, width, pts, hand = _stroke_parts(self.strokes[self.dragging_stroke_idx])
            pts[:] = [QPointF(o.x() + delta.x(), o.y() + delta.y())
                      for o in self._stroke_orig_pts]
            self.update()
            return
        if self.dragging_text_idx >= 0:
            pt, text, tcolor, wrap_x = self.texts[self.dragging_text_idx]
            # 用全局坐标换算：拖着字把窗口撑大时窗口会移位，用局部坐标会越拖越偏
            pt_inner_g = self._global_to_image(e.globalPos())
            new_pt = pt_inner_g - self._drag_offset
            # 限制拖动范围：字只能在图片外 MARGIN 像素内挪，不让它被拖到很远把窗口撑成巨无霸
            M = self._TEXT_DRAG_MARGIN
            w0 = self.origin_pix.width()
            h0 = self.origin_pix.height()
            new_pt = QPointF(min(max(new_pt.x(), -M), w0 + M),
                             min(max(new_pt.y(), -M), h0 + M))
            # 窗口尺寸固定（图片四周已常驻 M 余量）：字框不能超出窗口，超了就把锚点往回收，
            # 而不是去改窗口大小 —— 窗口不再 resize，就不会有扩窗那一瞬间的白闪
            new_pt = self._clamp_text_pt_in_window(new_pt, text, wrap_x)
            if abs(new_pt.x() - pt.x()) < 0.01 and abs(new_pt.y() - pt.y()) < 0.01:
                return
            nx0, ny0, nx1, ny1 = self._text_window_rect(new_pt, text, wrap_x)
            ox0, oy0, ox1, oy1 = self._text_window_rect(pt, text, wrap_x)
            self.texts[self.dragging_text_idx] = (new_pt, text, tcolor, wrap_x)  # wrap_x 不变，折行保持
            # 局部重绘：只刷「旧位置 + 新位置」的并集（整窗重画一次要 70ms，拖起来会卡）
            ux0 = int(min(ox0, nx0)) - 8
            uy0 = int(min(oy0, ny0)) - 8
            ux1 = int(max(ox1, nx1)) + 8
            uy1 = int(max(oy1, ny1)) + 8
            self.update(QRect(ux0, uy0, ux1 - ux0, uy1 - uy0))
            return
        if self.current_stroke:
            color, width, pts, hand = _stroke_parts(self.current_stroke)
            if getattr(self, '_click_cand', -1) >= 0:
                # 已经在拖画了：离开按下点超过 3px 就说明是在画线，不是想选中
                dx0 = pt_inner.x() - pts[0].x()
                dy0 = pt_inner.y() - pts[0].y()
                if dx0 * dx0 + dy0 * dy0 > 9.0:
                    self._click_cand = -1
            if hand and pts:
                # 归类掉 <1px 的重叠点：鼠标事件密集时点太多，渲染会变卡，画面却没变化
                dx = pt_inner.x() - pts[-1].x()
                dy = pt_inner.y() - pts[-1].y()
                if dx * dx + dy * dy < 1.0:
                    return
            pts.append(pt_inner)
            if hand and abs(self._rotation) < 0.01:
                # 只重绘刚画的一小段：整屏 2560x1600 重绘是拖动时最大的开销
                prev = pts[-2] if len(pts) >= 2 else pt_inner
                m = float(width) * 2.0 + 18.0
                x0 = int(min(prev.x(), pt_inner.x()) - m + self._pix_x)
                y0 = int(min(prev.y(), pt_inner.y()) - m + self._pix_y)
                x1 = int(max(prev.x(), pt_inner.x()) + m + self._pix_x) + 2
                y1 = int(max(prev.y(), pt_inner.y()) + m + self._pix_y) + 2
                self.update(QRect(x0, y0, x1 - x0, y1 - y0))
            else:
                self.update()

    def mouseReleaseEvent(self, e):
        # 只点击、没拖动 = 想选中这条线
        cand = getattr(self, '_click_cand', -1)
        self._click_cand = -1
        if getattr(self, '_suppress_drag', False):
            self._suppress_drag = False
            try:
                if hasattr(self, '_drag_pos'):
                    del self._drag_pos
            except Exception:
                pass
            return
        if self._rotating:
            self._rotating = False
            return
        # 线条拖动结束：位置真变化才记撤销
        if self.dragging_stroke_idx >= 0:
            idx = self.dragging_stroke_idx
            self.dragging_stroke_idx = -1
            moved = False
            if hasattr(self, '_stroke_orig_pts'):
                cur_pts = self.strokes[idx][2]
                if len(cur_pts) == len(self._stroke_orig_pts):
                    moved = any(abs(cur_pts[i].x() - self._stroke_orig_pts[i].x()) > 0.5
                                or abs(cur_pts[i].y() - self._stroke_orig_pts[i].y()) > 0.5
                                for i in range(len(cur_pts)))
            if moved and hasattr(self, '_stroke_before_snapshot'):
                self.undo_history.append(self._stroke_before_snapshot)
                self.redo_stack.clear()
                self._update_undo_label()
            for attr in ('_stroke_drag_start', '_stroke_orig_pts', '_stroke_before_snapshot', '_drag_pm'):
                if hasattr(self, attr):
                    delattr(self, attr)
            return
        if hasattr(self, '_drag_pos'):
            del self._drag_pos
            self._end_window_drag()
            self.unsetCursor()
        if self.dragging_text_idx >= 0:
            idx = self.dragging_text_idx
            cur_pt = self.texts[idx][0]
            self.dragging_text_idx = -1
            if hasattr(self, '_drag_start_pt') and cur_pt != self._drag_start_pt:
                # 位置真变化才记撤销；快照必须是移动前的状态，否则撤回时是"空步骤"
                if hasattr(self, '_drag_before_snapshot'):
                    self.undo_history.append(self._drag_before_snapshot)
                    self.redo_stack.clear()
                    self._update_undo_label()
            if hasattr(self, '_drag_start_pt'):
                del self._drag_start_pt
            if hasattr(self, '_drag_before_snapshot'):
                del self._drag_before_snapshot
            # 拖字期间窗口是「一次性扩到最大范围」的，松手这里收紧成刚好装下内容
            self._text_drag_expanded = False
            self._fit_content_to_window(True, force=True)
            return
        if self.current_stroke:
            color, width, pts, hand = _stroke_parts(self.current_stroke)
            if cand >= 0 and len(pts) < 2:
                # 只是点了一下线条：不生成空笔画，改为选中这条线
                self.current_stroke = None
                self._live.clear()
                self.selected_stroke_idx = cand
                self.update()
                if self._translate_mode:
                    self.setCursor(self._earth_cursor())
                return
            if hand and len(pts) >= 2:
                # 手绘笔触靠渲染时算（可变粗细），点集保持原始手感，撤销/移动都照原样
                self.current_stroke = (color, width, pts, True)
            self._snapshot()
            self.strokes.append(self.current_stroke)
            self.current_stroke = None
        if self._translate_mode:
            self.setCursor(self._earth_cursor())

    def keyPressEvent(self, e):
        if getattr(self, '_capturing_hotkey', False):
            mods = []
            if e.modifiers() & Qt.ControlModifier: mods.append("<ctrl>")
            if e.modifiers() & Qt.AltModifier: mods.append("<alt>")
            if e.modifiers() & Qt.ShiftModifier: mods.append("<shift>")
            key = e.key()
            if key in (Qt.Key_Control, Qt.Key_Alt, Qt.Key_Shift, Qt.Key_Meta):
                return  # 单独按修饰键不记录
            # 字母数字键
            if Qt.Key_A <= key <= Qt.Key_Z:
                k = chr(key).lower()
            elif Qt.Key_0 <= key <= Qt.Key_9:
                k = chr(key)
            else:
                k = None
            if k:
                hotkey = "+".join(mods + [k])
                CONFIG["hotkey"] = hotkey
                try:
                    (BASE_DIR / "config.json").write_text(
                        json.dumps(CONFIG, ensure_ascii=False, indent=2),
                        encoding="utf-8")
                except Exception:
                    pass
                self._capturing_hotkey = False
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.information(self, "快捷键已保存",
                                       f"新快捷键: {hotkey}\n重启程序后生效。")
            return
        if e.key() == Qt.Key_Escape:
            self.close()
            return
        # Delete 删除当前选中的线条（点中线条后按 Delete 即可删掉；计入撤销可回退）
        if e.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            # 文字输入框开着时，Delete 归输入框自己处理，别误删线条
            if getattr(self, '_text_edit', None) is not None:
                return
            idx = self.selected_stroke_idx
            if 0 <= idx < len(self.strokes):
                self._snapshot()
                del self.strokes[idx]
                self.selected_stroke_idx = -1
                self.update()
                _log_line("已删除选中线条 (idx=%d)" % idx)
                return


# ============================================================
# 全屏选区遮罩
# ============================================================
class SelectOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(QCursor(Qt.CrossCursor))
        self.setGeometry(QApplication.desktop().geometry())
        self.origin = QPoint()
        self.rubber = QRect()
        # 冻结画面：遮罩一出现就把当前桌面拍成一张图，之后底下窗口再怎么变都不影响
        self._screen_geo = _virtual_geometry()
        self.setGeometry(self._screen_geo)
        try:
            names = []
            for s in QApplication.screens():
                g = s.geometry()
                names.append("%s %dx%d@%d,%d dpr=%.2f" % (s.name(), g.width(), g.height(),
                                                          g.x(), g.y(), s.devicePixelRatio()))
            _log_line("屏幕布局: 虚拟桌面 %dx%d@%d,%d | %s" % (
                self._screen_geo.width(), self._screen_geo.height(),
                self._screen_geo.x(), self._screen_geo.y(), " ; ".join(names)))
        except Exception:
            pass
        try:
            _log_line("开始抓屏……")
            try:
                import ctypes
                _u = ctypes.windll.user32
                _h = _u.GetForegroundWindow()
                _t = ctypes.create_unicode_buffer(256)
                _c = ctypes.create_unicode_buffer(256)
                _u.GetWindowTextW(_h, _t, 256)
                _u.GetClassNameW(_h, _c, 256)
                _log_line("截屏时前台窗口: [%s] %s" % (_c.value, _t.value))
            except Exception:
                pass
            self.bg = _grab_virtual(self._screen_geo)
            _log_line("抓屏完成")
        except Exception as e:
            self.bg = QPixmap()
        # 抓屏补漏：微信等硬件加速窗口 BitBlt 只能抓到纯黑，用 PrintWindow 补画回来
        try:
            if not self.bg.isNull() and _black_ratio(self.bg) > 0.90:
                ratio = _black_ratio(self.bg)
                geo = (self._screen_geo.x(), self._screen_geo.y())
                size = (self._screen_geo.width(), self._screen_geo.height())
                if _is_remote_session():
                    # 远程桌面：屏幕抓不到，逐窗口合成是对的
                    _log_line("抓屏疑似失败（整张过黑 %.0f%%），远程会话，改用逐窗口合成兜底"
                              % (100.0 * ratio))
                    fb = _capture_by_windows(geo, size)
                else:
                    # 本地全屏 DX 程序：只抓那个全屏窗口，别把后面的窗口叠进来
                    _log_line("抓屏疑似失败（整张过黑 %.0f%%），按前台全屏窗口单独抓取"
                              % (100.0 * ratio))
                    fb = _capture_topmost_fullscreen(geo, size)
                if not fb.isNull():
                    self.bg = fb
            if not self.bg.isNull():
                _log_line("开始补画黑块窗口")
                self.bg = _patch_black_windows(self.bg, (self._screen_geo.x(), self._screen_geo.y()))
                _log_line("补画完成")
        except Exception as e:
            _log_line("抓屏补漏异常: %s" % e)
        print("[截图] 遮罩已显示（画面已冻结）", flush=True)

    def _fire_done(self):
        cb = getattr(self, "_done_cb", None)
        if callable(cb):
            try:
                cb()
            except Exception as e:
                _log_line("恢复旧截图窗失败: %r" % (e,))

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self.close()
            self.deleteLater()
            self._fire_done()
            return
        self.origin = e.pos()
        self.rubber = QRect()
        print("[截图] 按下", flush=True)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
            self.deleteLater()
            self._fire_done()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self.rubber = QRect(self.origin, e.pos()).normalized()
            self.update()

    def mouseReleaseEvent(self, e):
        print("[截图] 松开", self.rubber, flush=True)
        if self.rubber.width() < 5 or self.rubber.height() < 5:
            self.close()
            self._fire_done()
            return
        # 遮罩里画的已经是冻结图，直接从冻结图里裁，不用再拍一次屏幕
        self.hide()
        self.setAttribute(Qt.WA_DontShowOnScreen, True)
        global_pos = (self._screen_geo.topLeft() + self.rubber.topLeft())
        pix = self._crop_frozen(self.rubber)
        self.close()
        win = AnnotateWindow(pix, global_pos=global_pos)
        win.setAttribute(Qt.WA_DeleteOnClose)
        from PyQt5.QtWidgets import QApplication as _qa
        app = _qa.instance()
        if not hasattr(app, '_annotate_wins'):
            app._annotate_wins = []
        app._annotate_wins.append(win)
        win.destroyed.connect(lambda: app._annotate_wins.remove(win) if win in app._annotate_wins else None)
        # 先把上一张（几张）截图窗恢复出来，再让新窗浮上去，保证新窗在最上面
        self._fire_done()
        win.show()
        win.activateWindow()
        win.setFocus()
        self.deleteLater()

    def _crop_frozen(self, rect):
        """从冻结图里裁出选区（按遮罩窗口与冻结图的比例换算，兼容高分屏缩放）。"""
        if self.bg.isNull() or self.width() <= 0 or self.height() <= 0:
            return QPixmap()
        sx = self.bg.width() / float(self.width())
        sy = self.bg.height() / float(self.height())
        r = QRect(int(rect.x() * sx), int(rect.y() * sy),
                  int(rect.width() * sx), int(rect.height() * sy))
        pix = self.bg.copy(r)
        pix.setDevicePixelRatio(self.bg.devicePixelRatio())
        return pix

    def paintEvent(self, e):
        p = QPainter(self)
        if not self.bg.isNull():
            # 先画冻结的桌面，再盖半透明蒙版：画面静止，但选中区域仍受原蒙版影响
            p.drawPixmap(self.rect(), self.bg)
            p.fillRect(self.rect(), QColor(0, 0, 0, 120))
        else:
            p.fillRect(self.rect(), QColor(0, 0, 0, 120))
        if not self.rubber.isNull():
            p.setPen(QPen(QColor(0, 200, 255), 2))
            p.drawRect(self.rubber)


# ============================================================
# 密钥配置向导（语音 / 翻译）
# ============================================================
def _query_mimo_balance(api_key, timeout=8):
    """查小米 MiMo 账户余额。返回 (ok, 文本)。接口：GET /v1/platform/balance（sk- 开头的普通 Key）"""
    from urllib.request import Request, urlopen
    key = (api_key or "").strip()
    if not key:
        return False, "未填 Key"
    if not key.startswith("sk-"):
        return False, "需用 sk- 普通 Key（tp- 套餐 Key 查不了余额）"
    req = Request("https://api.xiaomimimo.com/v1/platform/balance",
                  headers={"Authorization": "Bearer " + key,
                           "User-Agent": "SpeedScreenshot"})
    with urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "ignore"))
    infos = data.get("balance_infos") or []
    if not infos:
        return True, "接口返回空"
    b = infos[0]
    cur = b.get("currency", "CNY")
    unit = "元" if cur == "CNY" else cur
    total = b.get("total_available", "—")
    cash = b.get("cash_balance", "—")
    gift = b.get("gift_balance", "—")
    txt = "总可用 %s %s（现金 %s / 赠金 %s）" % (total, unit, cash, gift)
    if not data.get("is_available", True):
        txt += " · 余额不足"
    return True, txt


class _BalanceWorker(QObject):
    done = pyqtSignal(bool, str)

    def __init__(self, key):
        super().__init__()
        self._key = key

    def run(self):
        try:
            ok, txt = _query_mimo_balance(self._key)
        except Exception as e:
            ok, txt = False, "查询失败：%s" % (str(e)[:60],)
        try:
            self.done.emit(ok, txt)
        except Exception:
            pass


class KeysDialog(QDialog):
    """给同事用的密钥配置窗口：粘贴自己的 key 即可，密钥只存本机。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("配置密钥（语音 / 翻译）")
        self.setMinimumWidth(620)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        lay = QVBoxLayout(self)

        tip = QLabel(
            "画线、加文字、保存图片等功能不需要密钥，装上就能用。\n"
            "只有「语音输入」和「翻译」需要你自己的 API 密钥，填好保存后重启程序生效。\n"
            "密钥只保存在本机 config.json，不会上传到任何服务器。")
        tip.setWordWrap(True)
        lay.addWidget(tip)

        form = QFormLayout()
        cur_mimo = CONFIG.get("mimo_api", {}).get("api_key", "")
        self.ed_mimo = QLineEdit(cur_mimo)
        self.ed_mimo.setPlaceholderText("小米 MiMo API Key（通常以 sk- 开头），留空则不支持语音")
        form.addRow("语音识别 MiMo Key", self.ed_mimo)

        cur_t = CONFIG.get("translate_api", {})
        self.ed_tappid = QLineEdit(cur_t.get("appid", ""))
        self.ed_tappid.setPlaceholderText("百度翻译开放平台 AppID，留空则不支持翻译")
        form.addRow("翻译 AppID", self.ed_tappid)

        self.ed_tsecret = QLineEdit(cur_t.get("secret", ""))
        self.ed_tsecret.setPlaceholderText("百度翻译密钥（与 AppID 配套）")
        form.addRow("翻译密钥", self.ed_tsecret)
        lay.addLayout(form)

        help_lbl = QLabel(
            '申请地址：语音 → <a href="https://platform.mimo.xiaomi.com">platform.mimo.xiaomi.com</a>；'
            '翻译 → <a href="https://fanyi-api.baidu.com/product/11">fanyi-api.baidu.com</a>'
            '（注册后选"通用翻译"，免费版每月 5 万字符，够日常标注用）')
        help_lbl.setWordWrap(True)
        help_lbl.setOpenExternalLinks(True)
        lay.addWidget(help_lbl)

        hint = QLabel("提示：改成自己的密钥后，产生的费用由各自账号承担，彼此互不影响。")
        hint.setWordWrap(True)
        lay.addWidget(hint)

        # ---- 余额（小米 MiMo 有官方查询接口；百度翻译开放平台没有，只能去控制台看）----
        bal_row = QHBoxLayout()
        bal_row.addWidget(QLabel("MiMo 余额："))
        self.lbl_balance = QLabel("查询中…")
        self.lbl_balance.setWordWrap(True)
        self.lbl_balance.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_balance.setStyleSheet("color:#555;")
        bal_row.addWidget(self.lbl_balance, 1)
        self.btn_balance = QPushButton("刷新")
        self.btn_balance.setFixedWidth(56)
        self.btn_balance.clicked.connect(self._refresh_balance)
        bal_row.addWidget(self.btn_balance)
        lay.addLayout(bal_row)

        self.lbl_tbalance = QLabel(
            '百度翻译：<a href="https://fanyi-api.baidu.com/manage/charge">'
            '控制台 → 财务中心</a> 看余额与已用字符（官方未开放余额接口）')
        self.lbl_tbalance.setWordWrap(True)
        self.lbl_tbalance.setOpenExternalLinks(True)
        lay.addWidget(self.lbl_tbalance)

        self._bal_thread = None
        self._bal_worker = None
        QTimer.singleShot(120, self._refresh_balance)

        # ---- 保存 / 取消按钮：窗口一打开就要有，不能等余额回调才创建 ----
        btns = QHBoxLayout()
        btns.addStretch(1)
        b_save = QPushButton("保存")
        b_cancel = QPushButton("取消")
        b_save.setDefault(True)
        b_save.clicked.connect(self._save)
        b_cancel.clicked.connect(self.reject)
        btns.addWidget(b_save)
        btns.addWidget(b_cancel)
        lay.addLayout(btns)

    def _refresh_balance(self):
        key = self.ed_mimo.text().strip()
        if self._bal_thread is not None and self._bal_thread.isRunning():
            return
        self.lbl_balance.setText("查询中…")
        self.btn_balance.setEnabled(False)
        worker = _BalanceWorker(key)
        from PyQt5.QtCore import QThread
        th = QThread(self)
        worker.moveToThread(th)
        th.started.connect(worker.run)
        worker.done.connect(self._on_balance)
        worker.done.connect(th.quit)
        self._bal_worker = worker
        self._bal_thread = th
        th.start()

    def _on_balance(self, ok, txt):
        try:
            self.lbl_balance.setText(("" if ok else "（未取到）") + txt)
            self.lbl_balance.setStyleSheet("color:#555;" if ok else "color:#c33;")
        finally:
            self.btn_balance.setEnabled(True)

    def closeEvent(self, e):
        th = self._bal_thread
        if th is not None and th.isRunning():
            th.quit()
            th.wait(1500)
        super().closeEvent(e)

    def _save(self):
        mimo = self.ed_mimo.text().strip()
        tappid = self.ed_tappid.text().strip()
        tsecret = self.ed_tsecret.text().strip()
        if bool(tappid) != bool(tsecret):
            QMessageBox.warning(self, "填写不完整",
                                "百度翻译的 AppID 和密钥需要同时填写，或者都留空。")
            return
        CONFIG.setdefault("mimo_api", {})["api_key"] = mimo
        CONFIG.setdefault("translate_api", {})["appid"] = tappid
        CONFIG["translate_api"]["secret"] = tsecret
        try:
            (BASE_DIR / "config.json").write_text(
                json.dumps(CONFIG, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            QMessageBox.warning(self, "保存失败", f"写入 config.json 失败：{e}")
            return
        _log_line("密钥已更新：语音=%s，翻译=%s" % ("有" if mimo else "无", "有" if tappid else "无"))
        self.accept()


_HOT_MOD_ALIASES = {
    "<ctrl>": "ctrl", "<shift>": "shift", "<alt>": "alt",
    "<cmd>": "cmd", "<meta>": "cmd",
}


def _parse_hotkey_str(s):
    """把 "<ctrl>+<shift>+a" / "<alt>+a" / "<f9>" 拆成 (修饰键集合, 主键标记)。"""
    mods, keytok = set(), ""
    for part in (s or "").split("+"):
        p = part.strip().lower()
        if not p:
            continue
        alias = _HOT_MOD_ALIASES.get(p)
        if alias:
            mods.add(alias)
        else:
            keytok = p
    return mods, keytok


def _hot_mod_of(key):
    """把修饰键（含左右变体）归一成 ctrl / shift / alt / cmd。"""
    from pynput import keyboard
    for attr, name in (
        ("ctrl", "ctrl"), ("ctrl_l", "ctrl"), ("ctrl_r", "ctrl"),
        ("shift", "shift"), ("shift_l", "shift"), ("shift_r", "shift"),
        ("alt", "alt"), ("alt_l", "alt"), ("alt_r", "alt"),
        ("cmd", "cmd"), ("cmd_l", "cmd"), ("cmd_r", "cmd"),
    ):
        k = getattr(keyboard.Key, attr, None)
        if k is not None and key == k:
            return name
    return None


def _hot_key_matches(key, keytok):
    """判断这次按下的键是不是热键的主键（支持 <f9> 这类特殊键，也支持普通字母）。"""
    from pynput import keyboard
    if not keytok:
        return False
    if keytok.startswith("<") and keytok.endswith(">"):
        target = getattr(keyboard.Key, keytok[1:-1], None)
        return target is not None and key == target
    if isinstance(key, keyboard.KeyCode):
        return (key.char or "").lower() == keytok
    return False


# 主键名 -> Windows 虚拟键码（用于钩子层精准比对这个键）
_HOT_VK_NAMES = {
    "space": 0x20, "enter": 0x0D, "return": 0x0D, "tab": 0x09,
    "esc": 0x1B, "backspace": 0x08, "delete": 0x2E, "insert": 0x2D,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "page_up": 0x21, "page_down": 0x22,
    "print_screen": 0x2C, "pause": 0x13, "caps_lock": 0x14,
}
_MOD_VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "cmd": 0x5B}


def _vk_of_keytok(keytok):
    """把主键标记（'a' / '<f9>' / '<space>' ...）换成 Windows 虚拟键码，取不到返回 0。"""
    k = (keytok or "").strip().lower()
    if not k:
        return 0
    if k.startswith("<") and k.endswith(">"):
        name = k[1:-1]
        if name in _HOT_VK_NAMES:
            return _HOT_VK_NAMES[name]
        if name.startswith("f") and name[1:].isdigit():
            n = int(name[1:])
            if 1 <= n <= 24:
                return 0x70 + n - 1
        return 0
    if len(k) == 1:
        if k.isalpha():
            return ord(k.upper())
        if k.isdigit():
            return ord(k)
        try:
            vk = ctypes.windll.user32.VkKeyScanW(ord(k))
            if vk != -1:
                return vk & 0xFF
        except Exception:
            pass
    return 0


PW_RENDERFULLCONTENT = 0x00000002


# ============================================================
# 系统级热键（RegisterHotKey）：按键在系统层被吃掉，前台程序完全收不到
# ============================================================
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
_HOTKEY_ID = 1
WM_HOTKEY = 0x0312
_MOD_FLAGS = {"ctrl": MOD_CONTROL, "shift": MOD_SHIFT, "alt": MOD_ALT, "cmd": MOD_WIN}


class NativeHotkey:
    """系统级热键（RegisterHotKey）：Windows 会直接把这个组合键吃掉，不再转给前台窗口，
    所以 CAD 快速看图之类的软件收不到 Alt+A，不会弹菜单、也不会切出别的窗口。

    跑在独立线程里自己泵消息（不依赖 Qt 事件循环——实测 Qt 的事件过滤器接不到 WM_HOTKEY）。
    """

    def __init__(self, on_hit):
        self._on_hit = on_hit
        self._thread = None
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._ok = False
        self._hwnd = 0
        self._mods = 0
        self._vk = 0
        self._wndproc = None

    def start(self, mods, vk, timeout=2.5):
        self.stop()
        self._mods, self._vk = int(mods), int(vk)
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._ok = False
        self._thread = threading.Thread(target=self._run, daemon=True, name="hotkey-native")
        self._thread.start()
        self._ready.wait(timeout)
        return self._ok

    def stop(self):
        try:
            if self._thread is not None:
                self._stop.set()
                self._thread.join(1.0)
        except Exception:
            pass
        self._thread = None

    def _run(self):
        import ctypes.wintypes as wt
        u = ctypes.windll.user32
        k = ctypes.windll.kernel32
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_long, wt.HWND, ctypes.c_uint,
                                     wt.WPARAM, wt.LPARAM)
        # 句柄/指针类返回值必须显式声明 restype，否则 64 位下会被截成 32 位整数，
        # 传回去就变成野指针（实测会在 RegisterClassW 里直接 access violation 崩线程）
        k.GetModuleHandleW.restype = wt.HMODULE
        k.GetModuleHandleW.argtypes = [wt.LPCWSTR]
        u.DefWindowProcW.argtypes = [wt.HWND, ctypes.c_uint, wt.WPARAM, wt.LPARAM]
        u.DefWindowProcW.restype = ctypes.c_long
        u.RegisterClassW.restype = wt.ATOM
        u.CreateWindowExW.restype = wt.HWND
        u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
                                      ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
        u.RegisterHotKey.restype = wt.BOOL
        u.RegisterHotKey.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
        u.UnregisterHotKey.restype = wt.BOOL
        u.UnregisterHotKey.argtypes = [wt.HWND, ctypes.c_int]
        u.DestroyWindow.restype = wt.BOOL
        u.DestroyWindow.argtypes = [wt.HWND]
        u.PeekMessageW.restype = wt.BOOL
        u.PeekMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, ctypes.c_uint,
                                   ctypes.c_uint, ctypes.c_uint]
        u.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
        u.DispatchMessageW.restype = ctypes.c_long
        u.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]

        def _proc(hwnd, msg, wp, lp):
            if msg == WM_HOTKEY:
                if not self._stop.is_set():
                    try:
                        self._on_hit()
                    except Exception:
                        pass
                return 0
            return u.DefWindowProcW(hwnd, msg, wp, lp)

        try:
            class WNDCLASS(ctypes.Structure):
                _fields_ = [("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC),
                            ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                            ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                            ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
                            ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR)]

            u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
            cls_name = "DoubaoShotHotkey_%d" % os.getpid()
            self._wndproc = WNDPROC(_proc)     # 留住引用，否则回调被回收
            wc = WNDCLASS()
            wc.lpfnWndProc = self._wndproc
            wc.hInstance = k.GetModuleHandleW(None)
            wc.lpszClassName = cls_name
            u.RegisterClassW(ctypes.byref(wc))
            hwnd = u.CreateWindowExW(0, cls_name, "", 0, 0, 0, 1, 1,
                                     None, None, k.GetModuleHandleW(None), None)
            self._hwnd = hwnd
            if hwnd:
                self._ok = bool(u.RegisterHotKey(hwnd, _HOTKEY_ID, self._mods, self._vk))
            self._ready.set()
            if not self._ok:
                return
            msg = wt.MSG()
            while not self._stop.is_set():
                if u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):   # PM_REMOVE
                    if msg.message == WM_HOTKEY:
                        if not self._stop.is_set():
                            try:
                                self._on_hit()
                            except Exception:
                                pass
                    else:
                        u.TranslateMessage(ctypes.byref(msg))
                        u.DispatchMessageW(ctypes.byref(msg))
                else:
                    time.sleep(0.008)
            u.UnregisterHotKey(hwnd, _HOTKEY_ID)
            u.DestroyWindow(hwnd)
        except Exception as e:
            _log_line("系统级热键线程异常: %r" % (e,))
            self._ready.set()



def _black_ratio(pix, step=16):
    """估算整张图有多少比例的纯黑像素（用于判断本次抓屏是否失败）。"""
    try:
        img = pix.toImage()
        n = dark = 0
        for y in range(0, img.height(), step):
            for x in range(0, img.width(), step):
                c = img.pixelColor(x, y)
                n += 1
                if c.red() < 24 and c.green() < 24 and c.blue() < 24:
                    dark += 1
        return (dark / float(n)) if n else 1.0
    except Exception:
        return 0.0


def _virtual_geometry():
    """所有显示器拼起来的虚拟桌面范围（多屏时比 desktopprimaryScreen 靠谱）。"""
    try:
        rect = QRect()
        for s in QApplication.screens():
            rect = rect.united(s.geometry())
        if rect.isNull() or rect.width() <= 0 or rect.height() <= 0:
            rect = QApplication.primaryScreen().geometry()
        return rect
    except Exception:
        return QApplication.primaryScreen().geometry()


def _grab_virtual(geo):
    """逐个显示器抓屏再拼成一张：负坐标/异形排列/多屏都能覆盖全。"""
    dpr = 1.0
    try:
        dpr = max([s.devicePixelRatio() for s in QApplication.screens()] or [1.0])
    except Exception:
        dpr = 1.0
    out = QPixmap(int(geo.width() * dpr), int(geo.height() * dpr))
    out.fill(QColor(0, 0, 0))
    out.setDevicePixelRatio(dpr)
    p = QPainter(out)
    for s in QApplication.screens():
        try:
            shot = s.grabWindow(0)
        except Exception:
            continue
        if shot.isNull():
            continue
        r = s.geometry().translated(-geo.topLeft())
        p.drawPixmap(QRect(r.x(), r.y(), r.width(), r.height()), shot)
    p.end()
    return out


def _window_to_image(u32, g32, hwnd, w, h):
    """用 PrintWindow 把某个窗口画出来；PW_RENDERFULLCONTENT 不行就退回普通模式。"""
    if w <= 0 or h <= 0 or w > 8000 or h > 8000:
        return None
    hdc = u32.GetDC(0)
    mdc = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, w, h)
    old = g32.SelectObject(mdc, bmp)
    try:
        from ctypes import wintypes

        class _BIH(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long),
                        ("biHeight", ctypes.c_long), ("biPlanes", wintypes.WORD),
                        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                        ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD),
                        ("biClrImportant", wintypes.DWORD)]

        class _BI(ctypes.Structure):
            _fields_ = [("bmiHeader", _BIH), ("bmiColors", wintypes.DWORD * 3)]

        for flag in (PW_RENDERFULLCONTENT, 0):
            try:
                ok = u32.PrintWindow(hwnd, mdc, flag)
            except Exception:
                ok = 0
            if not ok:
                continue
            buf = ctypes.create_string_buffer(w * h * 4)
            bi = _BI()
            bi.bmiHeader.biSize = ctypes.sizeof(_BIH)
            bi.bmiHeader.biWidth = w
            bi.bmiHeader.biHeight = -h
            bi.bmiHeader.biPlanes = 1
            bi.bmiHeader.biBitCount = 32
            bi.bmiHeader.biCompression = 0
            if not g32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0):
                continue
            qimg = QImage(buf.raw, w, h, w * 4, QImage.Format_RGB32)
            if qimg.isNull():
                continue
            dark = n = 0
            for yy in range(0, h, 24):
                for xx in range(0, w, 24):
                    px = qimg.pixel(xx, yy)
                    n += 1
                    if (px & 0xFFFFFF) < 0x181818:
                        dark += 1
            if n and dark / float(n) > 0.98:
                continue        # 这个窗口也画不出来（真黑），换下一个标志试
            return qimg.copy()
        return None
    finally:
        try:
            g32.SelectObject(mdc, old)
            g32.DeleteObject(bmp)
            g32.DeleteDC(mdc)
            u32.ReleaseDC(0, hdc)
        except Exception:
            pass


def _capture_by_windows(origin, size):
    """抓屏失败的兜底：不走屏幕数据，改成让每个窗口自己画一遍，再按层级叠起来。

    远程桌面（RDP）等场景下 GDI 抓屏会整张全黑，但 PrintWindow 仍能拿到窗口内容。
    """
    try:
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        g32 = ctypes.windll.gdi32
        ox, oy = int(origin[0]), int(origin[1])
        w, h = int(size[0]), int(size[1])
        out = QPixmap(w, h)
        out.fill(QColor(0, 0, 0))

        def _cls(hwnd):
            try:
                b = ctypes.create_unicode_buffer(256)
                u32.GetClassNameW(hwnd, b, 256)
                return b.value
            except Exception:
                return ""

        def _rect(hwnd):
            r = wintypes.RECT()
            if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
                return None
            return r

        # 1) 先画壁纸（Progman / WorkerW 是桌面窗口）
        for base in ("Progman", "WorkerW"):
            hwnd = u32.FindWindowW(base, None)
            if hwnd:
                img = _window_to_image(u32, g32, hwnd, w, h)
                if img is not None:
                    painter = QPainter(out)
                    painter.drawImage(QRect(0, 0, w, h), img)
                    painter.end()
                    break

        # 2) 按 z 序从底往上叠窗口（GetTopWindow 拿到的是最上层，所以要反过来）
        hwnds = []
        hwnd = u32.GetTopWindow(0)
        guard = 0
        while hwnd and guard < 500:
            guard += 1
            hwnds.append(hwnd)
            try:
                hwnd = u32.GetWindow(hwnd, 2)   # GW_HWNDNEXT
            except Exception:
                break

        mypid = os.getpid()
        painted = 0
        for hwnd in reversed(hwnds):
            try:
                if not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd):
                    continue
                pid = wintypes.DWORD()
                u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == mypid:
                    continue
                cls = _cls(hwnd)
                if cls in ("Progman", "WorkerW"):
                    continue
                r = _rect(hwnd)
                if not r:
                    continue
                l, t = r.left - ox, r.top - oy
                ww, wh = r.right - r.left, r.bottom - r.top
                if ww < 40 or wh < 40:
                    continue
                x0, y0 = max(0, l), max(0, t)
                x1, y1 = min(w, l + ww), min(h, t + wh)
                if x1 - x0 < 40 or y1 - y0 < 40:
                    continue
                img = _window_to_image(u32, g32, hwnd, ww, wh)
                if img is None:
                    continue
                painter = QPainter(out)
                painter.drawImage(QRect(x0, y0, x1 - x0, y1 - y0), img,
                                  QRect(x0 - l, y0 - t, x1 - x0, y1 - y0))
                painter.end()
                painted += 1
            except Exception:
                continue
        _log_line("抓屏兜底：逐窗口合成，成功绘制 %d 个窗口" % painted)
        return out
    except Exception as e:
        _log_line("抓屏兜底失败: %s" % e)
        return QPixmap()


def _is_remote_session():
    try:
        return bool(ctypes.windll.user32.GetSystemMetrics(0x1000))   # SM_REMOTESESSION
    except Exception:
        return False


def _capture_topmost_fullscreen(origin, size):
    """前台是全屏 DX 应用（CAD 快速看图的全屏模式等）时，屏幕 BitBlt 拿到的是纯黑。
    这时只把"盖住大半屏幕、层级最高"的那一个窗口用 PrintWindow 画出来，
    绝不逐个窗口合成——否则被它挡住的微信、音频面板全会被叠进截图里。"""
    try:
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        g32 = ctypes.windll.gdi32
        ox, oy = int(origin[0]), int(origin[1])
        vw, vh = int(size[0]), int(size[1])
        mypid = os.getpid()
        best = [None]
        zseq = [0]
        _SKIP = ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd")

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _cb(hwnd, _lp):
            z = zseq[0]
            zseq[0] += 1
            try:
                if best[0] is not None:
                    return True
                if not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd):
                    return True
                buf = ctypes.create_unicode_buffer(256)
                u32.GetClassNameW(hwnd, buf, 256)
                if buf.value in _SKIP:
                    return True
                pid = wintypes.DWORD()
                u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == mypid:
                    return True
                r = wintypes.RECT()
                if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
                    return True
                ww, wh = r.right - r.left, r.bottom - r.top
                if ww < vw * 0.6 or wh < vh * 0.6:
                    return True
                best[0] = (z, int(hwnd), (r.left, r.top, ww, wh))
            except Exception:
                pass
            return True

        u32.EnumWindows(_cb, 0)
        if not best[0]:
            return QPixmap()
        _z, hwnd, (wl, wt, ww, wh) = best[0]
        img = _window_to_image(u32, g32, hwnd, ww, wh)
        if img is None:
            _log_line("全屏窗口 PrintWindow 没取到画面")
            return QPixmap()
        out = QPixmap(vw, vh)
        out.fill(QColor(0, 0, 0))
        p = QPainter(out)
        p.drawImage(QRect(wl - ox, wt - oy, ww, wh), img)
        p.end()
        _log_line("抓屏全黑：改为只抓前台全屏窗口（PrintWindow）")
        return out
    except Exception as e:
        _log_line("全屏窗口抓取失败: %s" % e)
        return QPixmap()


def _patch_black_windows(pix, origin=(0, 0), force=False):
    """把抓屏里"整块纯黑"的窗口用 PrintWindow(PW_RENDERFULLCONTENT) 重画回来。

    新版微信等程序用 DirectComposition 渲染，BitBlt / grabWindow 抓到的是一块纯黑；
    PrintWindow 带 PW_RENDERFULLCONTENT 能把这类窗口的内容取出来。
    force=True 时不判黑块、对所有候选窗口都重画（仅测试用）。
    """
    out = pix
    try:
        if pix.isNull():
            return out
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        g32 = ctypes.windll.gdi32

        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long),
                        ("biHeight", ctypes.c_long), ("biPlanes", wintypes.WORD),
                        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                        ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD),
                        ("biClrImportant", wintypes.DWORD)]

        class BITMAPINFO(ctypes.Structure):
            _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

        img = pix.toImage()
        pw, ph = img.width(), img.height()
        ox, oy = int(origin[0]), int(origin[1])
        mypid = os.getpid()
        cands = []
        zseq = [0]
        # 只允许补画"当前前台程序"自己的窗口：
        # 抓屏时前台是谁，画面就该是谁；被它挡在后面的窗口一律不准画进来，
        # 否则就会出现"截图里冒出资源管理器/微信"的怪现象。
        fg_pid = [0]
        try:
            _fg = u32.GetForegroundWindow()
            _p = wintypes.DWORD()
            u32.GetWindowThreadProcessId(_fg, ctypes.byref(_p))
            fg_pid[0] = _p.value
        except Exception:
            fg_pid[0] = 0
        # 整屏几乎全黑：说明前台全屏程序（CAD 快速看图这类 DX 全屏）BitBlt 抓不到。
        # 这时只要补画"盖住全屏的那一个窗口"，被它挡住的窗口一个都不能碰，
        # 否则微信、Nahimic 之类会被一层层叠进截图里，看着像自己弹出来了。
        whole_dark = 0.0
        try:
            dk = tn = 0
            for yy in range(0, ph, 32):
                for xx in range(0, pw, 32):
                    c = img.pixelColor(xx, yy)
                    tn += 1
                    if c.red() < 24 and c.green() < 24 and c.blue() < 24:
                        dk += 1
            whole_dark = (dk / float(tn)) if tn else 0.0
        except Exception:
            whole_dark = 0.0
        full_black = whole_dark >= 0.85
        # 这些是桌面/任务栏/输入法一类的系统窗口，重画它们只会把整屏涂成壁纸，必须跳过
        _SKIP_CLASSES = (
            "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
            "TaskListThumbnailWnd", "ForegroundStaging", "InputSiteWindowClass",
            "Windows.UI.Core.CoreWindow", "MsgrIMEWindowClass", "IME",
            "CabinetWClass", "ExploreWClass", "ApplicationFrameWindow",
        )

        def _class_of(hwnd):
            try:
                buf = ctypes.create_unicode_buffer(256)
                u32.GetClassNameW(hwnd, buf, 256)
                return buf.value
            except Exception:
                return ""

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _cb(hwnd, _lp):
            z = zseq[0]
            zseq[0] += 1
            try:
                if not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd):
                    return True
                if _class_of(hwnd) in _SKIP_CLASSES:
                    return True
                pid = wintypes.DWORD()
                u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == mypid:
                    return True
                if fg_pid[0] and pid.value != fg_pid[0]:
                    return True     # 不是当前前台程序的窗口，不补画
                r = wintypes.RECT()
                if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
                    return True
                l, t, rr, bb = r.left - ox, r.top - oy, r.right - ox, r.bottom - oy
                if rr <= 0 or bb <= 0 or l >= pw or t >= ph:
                    return True
                x0, y0 = max(0, l), max(0, t)
                x1, y1 = min(pw, rr), min(ph, bb)
                if x1 - x0 < 200 or y1 - y0 < 150:
                    return True
                if not force:
                    dark = n = 0
                    bx0, by0, bx1, by1 = x1, y1, x0, y0
                    for yy in range(y0, y1, 24):
                        for xx in range(x0, x1, 24):
                            c = img.pixelColor(xx, yy)
                            n += 1
                            if c.red() < 24 and c.green() < 24 and c.blue() < 24:
                                dark += 1
                                if xx < bx0: bx0 = xx
                                if yy < by0: by0 = yy
                                if xx > bx1: bx1 = xx
                                if yy > by1: by1 = yy
                    if not n or dark / float(n) <= 0.90:
                        return True
                    # 只重画真正黑掉的那块，避免把整窗内容盖到别的地方
                    if bx1 - bx0 >= 8 and by1 - by0 >= 8:
                        x0, y0, x1, y1 = bx0, by0, bx1 + 1, by1 + 1
                cands.append((int(hwnd), l, t, rr - l, bb - t, x0, y0, x1, y1, z))
            except Exception:
                pass
            return True

        u32.EnumWindows(_cb, 0)
        if not cands:
            return out

        def _cover_ratio(a, b):
            """a 有多大比例被 b 盖住"""
            ix = min(a[2], b[2]) - max(a[0], b[0])
            iy = min(a[3], b[3]) - max(a[1], b[1])
            if ix <= 0 or iy <= 0:
                return 0.0
            area = (a[2] - a[0]) * (a[3] - a[1]) or 1
            return (ix * iy) / float(area)

        if full_black:
            # 全屏黑：只补画盖住大半屏幕、层级最高的那一个窗口
            big = [c for c in cands if c[3] * c[4] >= 0.60 * pw * ph]
            if big:
                big.sort(key=lambda c: c[9])
                cands = big[:1]
                _log_line("抓屏全黑（%.0f%%），只补画最前台全屏窗口" % (100.0 * whole_dark))
            else:
                cands = []
        else:
            # 局部黑块：被上层窗口盖住的窗口不补画，否则会出现"多个窗口叠在一起"的怪图
            keep, covered = [], []
            for c in cands:
                rect = (c[1], c[2], c[1] + c[3], c[2] + c[4])
                if any(_cover_ratio(rect, r) >= 0.80 for r in covered):
                    continue
                keep.append(c)
                covered.append(rect)
            cands = keep

        patches = 0
        for hwnd, wl, wt, ww, wh, x0, y0, x1, y1, _z in reversed(cands):
            hdc = u32.GetDC(0)
            mdc = g32.CreateCompatibleDC(hdc)
            bmp = g32.CreateCompatibleBitmap(hdc, ww, wh)
            old = g32.SelectObject(mdc, bmp)
            try:
                if not u32.PrintWindow(hwnd, mdc, PW_RENDERFULLCONTENT):
                    continue
                buf = ctypes.create_string_buffer(ww * wh * 4)
                bi = BITMAPINFO()
                bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                bi.bmiHeader.biWidth = ww
                bi.bmiHeader.biHeight = -wh
                bi.bmiHeader.biPlanes = 1
                bi.bmiHeader.biBitCount = 32
                bi.bmiHeader.biCompression = 0
                if not g32.GetDIBits(mdc, bmp, 0, wh, buf, ctypes.byref(bi), 0):
                    continue
                qimg = QImage(buf.raw, ww, wh, ww * 4, QImage.Format_RGB32)
                if qimg.isNull():
                    continue
                # 窗口内容自身也全黑 → 说明它确实没画东西，跳过
                if not force:
                    dark = n = 0
                    for yy in range(0, wh, 24):
                        for xx in range(0, ww, 24):
                            px = qimg.pixel(xx, yy)
                            n += 1
                            if (px & 0xFFFFFF) < 0x181818:
                                dark += 1
                    if not n or dark / float(n) > 0.98:
                        continue
                painter = QPainter(out)
                painter.drawImage(
                    QRect(x0, y0, x1 - x0, y1 - y0), qimg,
                    QRect(x0 - wl, y0 - wt, x1 - x0, y1 - y0))
                painter.end()
                patches += 1
                _log_line("补画窗口: [%s] %dx%d@%d,%d" % (_class_of(hwnd), ww, wh, wl, wt))
            finally:
                try:
                    g32.SelectObject(mdc, old)
                    g32.DeleteObject(bmp)
                    g32.DeleteDC(mdc)
                    u32.ReleaseDC(0, hdc)
                except Exception:
                    pass
        if patches:
            _log_line("抓屏补救：用 PrintWindow 重画了 %d 个黑块窗口" % patches)
    except Exception as e:
        _log_line("抓屏补救失败: %s" % e)
    return out


# ============================================================
# 开机自动启动（计划任务：登录触发 + 最高权限，静默常驻、不弹 UAC）
# 注：旧的「注册表 Run 项」和「启动文件夹 vbs」都是普通权限启动，
#     遇到以管理员运行的 CAD / 其他提权窗口时热键会被 UIPI 掐掉，
#     所以统一改用计划任务，登录即以最高权限拉起。
# ============================================================
_AUTOSTART_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_AUTOSTART_VALUE = "快速截图"
_AUTOSTART_TASK = "快速截图"


def _autostart_command():
    """开机要执行的命令行：打包版=exe 本身；源码版=pythonw + 脚本。"""
    if getattr(sys, 'frozen', False):
        return '"%s"' % sys.executable
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")
    runner = pyw if pyw.exists() else exe
    return '"%s" "%s"' % (runner, Path(__file__).resolve())


def _autostart_vbs_path():
    appdata = os.environ.get("APPDATA") or ""
    if not appdata:
        return None
    return (Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            / "Startup" / "快速截图.vbs")


def _write_autostart_vbs():
    """兜底方案：往「启动」文件夹放一个隐藏窗口的 VBS 启动项（不需要注册表权限）。"""
    p = _autostart_vbs_path()
    if p is None:
        return False
    try:
        cmd = _autostart_command().replace('"', '""')
        content = ('CreateObject("WScript.Shell").Run "%s", 0, False\r\n' % cmd)
        p.parent.mkdir(parents=True, exist_ok=True)
        # WSH 支持 UTF-16 脚本，避免中文路径被 ANSI 编码弄坏
        with open(str(p), "w", encoding="utf-16") as f:
            f.write(content)
        return True
    except Exception as e:
        _log_line("写启动文件夹启动项失败: %s" % e)
        return False


def _autostart_command_in_registry():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _AUTOSTART_RUN_KEY) as k:
            val, _t = winreg.QueryValueEx(k, _AUTOSTART_VALUE)
            return str(val)
    except Exception:
        return ""


def _run_schtasks(args, timeout=20):
    """调 schtasks.exe，返回 (returncode, 输出)。创建/删除最高权限任务需要管理员。"""
    try:
        p = subprocess.run(["schtasks.exe"] + args, capture_output=True, text=True,
                           timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()
    except Exception as e:
        return -1, str(e)


def _autostart_enabled():
    rc, _ = _run_schtasks(["/query", "/tn", _AUTOSTART_TASK])
    if rc == 0:
        return True
    p = _autostart_vbs_path()
    if p is not None and p.exists():
        return True
    return bool(_autostart_command_in_registry())


def _delete_legacy_autostart():
    """清掉旧的两条非提权自启（注册表 Run 项、启动文件夹 vbs）。"""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _AUTOSTART_RUN_KEY,
                            0, winreg.KEY_SET_VALUE) as k:
            try:
                winreg.DeleteValue(k, _AUTOSTART_VALUE)
            except FileNotFoundError:
                pass
    except Exception:
        pass
    p = _autostart_vbs_path()
    try:
        if p is not None and p.exists():
            p.unlink()
    except Exception:
        pass


def _write_autostart_registry():
    """兜底二：写 HKCU 的 Run 项。免管理员，但同样是普通权限启动。"""
    import winreg
    try:
        cmd = _autostart_command()
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _AUTOSTART_RUN_KEY,
                                0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, _AUTOSTART_VALUE, 0, winreg.REG_SZ, cmd)
        return True
    except Exception as e:
        _log_line("写注册表启动项失败: %s" % e)
        return False


def _set_autostart(enabled):
    """开启：优先建「登录时触发 + 最高权限」计划任务（需要管理员）；
    建不了依次退回启动文件夹 VBS、注册表 Run 项（都免管理员）。
    返回值："task" 计划任务 / "vbs" 启动文件夹 / "reg" 注册表 / "off" 已关闭 / "" 失败。"""
    _delete_legacy_autostart()
    if not enabled:
        rc, out = _run_schtasks(["/delete", "/tn", _AUTOSTART_TASK, "/f"])
        if rc != 0 and ("找不到" not in out and "cannot find" not in out.lower()):
            _log_line("删除开机自启计划任务失败: %s" % out[:200])
            return ""
        return "off"
    rc, out = _run_schtasks(["/create", "/tn", _AUTOSTART_TASK,
                             "/tr", _autostart_command(),
                             "/sc", "onlogon", "/rl", "highest", "/f"])
    if rc == 0:
        _log_line("开机自启：计划任务已创建（最高权限）")
        return "task"
    _log_line("创建开机自启计划任务失败(需管理员权限): %s" % out[:200])
    if _write_autostart_vbs():
        _log_line("开机自启：已退回启动文件夹 VBS（普通权限）")
        return "vbs"
    # VBS 被安全软件拦掉时再试注册表 Run 项
    if _write_autostart_registry():
        _log_line("开机自启：已退回注册表 Run 项（普通权限）")
        return "reg"
    return ""


# ============================================================
# 主程序
# ============================================================
class MainApp(QObject):
    trigger = pyqtSignal()
    update_ready = pyqtSignal(object)   # 更新检查/下载线程 → 主线程回传

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.app.setQuitOnLastWindowClosed(False)
        self.trigger.connect(self._do_capture)
        self.listener = None
        self._hotkey_modal = False   # 正在设置快捷键时为 True，热键监听暂停
        self._modal_depth = 0        # 有模态弹窗时 >0，此时热键不触发截图
        self._notices = []           # 非模态提示框引用（提示框开着也照样能截图）
        self._suspended_wins = []    # 截图时临时藏起来的旧截图窗（选完原样恢复）
        self._width_before = None    # 拖笔宽滑块前的快照，松手时记一次撤销
        # 键盘钩子线程绝不直接碰 Qt/COM：只打一个线程安全旗子，
        # 由主线程 60ms 轮询取走再截图（否则 CAD 等进程占着输入同步时
        # 会抛 0x8001010D RPC_E_CANTCALLOUT_ININPUTSYNCCALL 把钩子线程带崩）
        self._shot_flag = threading.Event()
        self._shot_timer = QTimer()
        self._shot_timer.timeout.connect(self._poll_shot_flag)
        self._shot_timer.start(60)

        self.tray = QSystemTrayIcon(self.app.style().standardIcon(QStyle.SP_DialogYesButton))
        self.tray.setToolTip("快速截图")
        self.menu = QMenu()
        self.act_shot = self.menu.addAction("截图")
        self.act_shot.triggered.connect(self._do_capture)
        act_hotkey = self.menu.addAction("设置快捷键")
        act_hotkey.triggered.connect(self._change_hotkey)
        act_keys = self.menu.addAction("配置密钥（语音/翻译）")
        act_keys.triggered.connect(self._open_keys_dialog)
        self.act_autostart = self.menu.addAction("开机自动启动")
        self.act_autostart.setCheckable(True)
        self.act_autostart.setChecked(_autostart_enabled())
        self.act_autostart.triggered.connect(self._toggle_autostart)
        act_check_update = self.menu.addAction("检查更新（v%s）" % APP_VERSION)
        act_check_update.triggered.connect(lambda: self._check_update_async(manual=True))
        self.menu.addSeparator()
        act_quit = self.menu.addAction("退出")
        act_quit.triggered.connect(self.quit_app)
        self.tray.setContextMenu(self.menu)
        self.tray.show()

        # 已开启自启但 exe 被移动过 → 顺手把注册表里的路径修正回来
        # 旧版自启（注册表 Run 项 / 启动文件夹 vbs）都是普通权限，
        # 遇到提权程序前台会热键失灵 → 发现旧项就自动迁移成最高权限计划任务
        try:
            if not _autostart_enabled():
                legacy = _autostart_command_in_registry().strip()
                vbs = _autostart_vbs_path()
                if legacy or (vbs is not None and vbs.exists()):
                    if _set_autostart(True):
                        _log_line("开机自启已迁移为计划任务（最高权限）")
        except Exception:
            pass

        self._apply_hotkey(CONFIG["hotkey"])
        # 没配过密钥的新用户：给一次轻提示（不打断操作）
        try:
            has_mimo = bool(CONFIG.get("mimo_api", {}).get("api_key"))
            has_trans = bool(CONFIG.get("translate_api", {}).get("appid"))
            if not has_mimo and not has_trans:
                self.tray.showMessage(
                    "快速截图",
                    "截图标注可直接使用；语音和翻译需要你自己的密钥。\n右键托盘图标 → 配置密钥（语音/翻译）。",
                    QSystemTrayIcon.Information, 6000)
        except Exception:
            pass
        # 每5秒检查快捷键监听是否存活
        self._hotkey_checker = QTimer()
        self._hotkey_checker.timeout.connect(self._check_listener)
        self._hotkey_checker.start(5000)

        # 自动升级：启动 20 秒后查一次（不挡启动），之后按 check_hours 周期查
        self.update_ready.connect(self._on_update_found)
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._check_update_async)
        try:
            hours = float((CONFIG.get("update") or {}).get("check_hours", 6) or 6)
        except Exception:
            hours = 6.0
        self._update_timer.start(int(max(1.0, hours) * 3600 * 1000))
        QTimer.singleShot(20000, self._check_update_async)

    # ---------------- 自动升级 ----------------
    def _check_update_async(self, manual=False):
        src = _update_source()
        if not src:
            if manual:
                self.tray.showMessage(
                    "快速截图",
                    "还没配置更新源。把新版本目录（共享盘路径或 http 地址）填到 config.json 的 update.source。",
                    QSystemTrayIcon.Information, 6000)
            return
        threading.Thread(target=self._check_update_worker, args=(src, manual), daemon=True).start()

    def _check_update_worker(self, src, manual):
        try:
            m = _read_manifest(src)
            if not m:
                if manual:
                    self.update_ready.emit({"_manual_fail": True})
                return
            if _ver_key(m.get("version")) <= _ver_key(APP_VERSION):
                if manual:
                    self.update_ready.emit({"_manual_none": True})
                return
            snooze = int((CONFIG.get("update") or {}).get("snooze_until") or 0)
            if not manual and time.time() < snooze:
                return
            payload = dict(m)
            payload["_src"] = src
            self.update_ready.emit(payload)
        except Exception as e:
            _log_line("检查更新异常: %r" % (e,))

    def _manual_notice(self, text, warn=False):
        """手动检查更新后的明确反馈：置顶弹窗，不用托盘气泡，避免被系统通知抑制而看不到。"""
        try:
            box = QMessageBox(QMessageBox.Warning if warn else QMessageBox.Information,
                              "快速截图", text, QMessageBox.Ok, None)
            box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            box.setAttribute(Qt.WA_DeleteOnClose, True)
            self._notices.append(box)
            box.show()
            box.raise_()
            box.activateWindow()
        except Exception as e:
            _log_line("手动提示弹窗异常: %r" % (e,))

    def _on_update_found(self, payload):
        if payload.get("_manual_none"):
            self._manual_notice("已经是最新版本 v%s。" % APP_VERSION)
            return
        if payload.get("_manual_fail"):
            self._manual_notice("检查更新失败：更新源访问不到（网络不通或共享盘路径有误）。", warn=True)
            return
        if payload.get("_dl_fail"):
            self.tray.showMessage("快速截图", "更新包下载失败，已保持当前版本。详见运行日志。",
                                  QSystemTrayIcon.Warning, 6000)
            return
        if payload.get("_restart"):
            self.quit_app()
            return
        ver = str(payload.get("version") or "")
        notes = str(payload.get("notes") or "").strip()
        try:
            box = QMessageBox(QMessageBox.Information, "发现新版本 v%s" % ver,
                              "快速截图有新版本可用：v%s → v%s" % (APP_VERSION, ver),
                              QMessageBox.NoButton, None)
            box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            info = notes if notes else "（未提供更新说明）"
            box.setInformativeText(info + "\n\n更新会下载新版并自动重启程序，当前截图不会被保存到别处。")
            yes = box.addButton("立即更新", QMessageBox.AcceptRole)
            later = box.addButton("稍后再说", QMessageBox.RejectRole)
            box.setDefaultButton(yes)

            def _on_click(btn):
                if btn is yes:
                    self._apply_update(payload)
                else:
                    cfg = CONFIG.setdefault("update", {})
                    cfg["snooze_until"] = int(time.time()) + 24 * 3600
                    _save_config()

            box.buttonClicked.connect(_on_click)
            box.setAttribute(Qt.WA_DeleteOnClose, True)
            self._notices.append(box)
            box.show()          # 非模态：弹着的时候照样能按热键截图
            box.raise_()
            box.activateWindow()
        except Exception as e:
            _log_line("更新提示异常: %r" % (e,))

    def _apply_update(self, payload):
        if not getattr(sys, "frozen", False):
            self._notice("快速截图",
                         "当前是源码运行模式，不能自我替换。\n打包成 exe 后再点立即更新即可自动升级。",
                         QMessageBox.Information)
            return
        self.tray.showMessage("快速截图", "正在下载新版本，完成后自动重启…",
                              QSystemTrayIcon.Information, 4000)
        threading.Thread(target=self._download_then_restart, args=(payload,), daemon=True).start()

    def _download_then_restart(self, payload):
        import tempfile
        dest = str(Path(tempfile.gettempdir()) / ("jj_new_%d.exe" % os.getpid()))
        if not _download_new_exe(payload["_src"], payload, dest):
            self.update_ready.emit({"_dl_fail": True})
            return
        if _spawn_self_replace(dest):
            self.update_ready.emit({"_restart": True})
        else:
            self.update_ready.emit({"_dl_fail": True})

    def _toggle_autostart(self, checked):
        mode = _set_autostart(bool(checked))
        ok = (mode == "off") if not checked else bool(mode)
        if ok:
            self.act_autostart.setChecked(bool(checked))
            _log_line("开机自动启动: %s（方式 %s）" % ("已开启" if checked else "已关闭", mode))
            try:
                if not checked:
                    msg = "已关闭开机自动启动"
                elif mode in ("vbs", "reg"):
                    msg = ("已设置为开机自启（普通权限启动）。\n"
                           "如果 CAD 以管理员身份运行，热键可能失效；"
                           "需要更高权限可手动在「任务计划程序」里把「快速截图」设为最高权限。")
                else:
                    msg = "已开启开机自动启动，下次开机自动在托盘待命"
                self.tray.showMessage("快速截图", msg, QSystemTrayIcon.Information, 6000)
            except Exception:
                pass
        else:
            self.act_autostart.setChecked(not bool(checked))
            self._notice(
                "设置失败",
                "开机自启没有设置成功，可能被安全软件拦截。\n"
                "可以稍后再试一次，或手动把「快速截图.exe」的快捷方式放进启动文件夹。")

    def _open_keys_dialog(self):
        dlg = KeysDialog()
        if self._modal(dlg.exec_) != QDialog.Accepted:
            return
        ask = self._modal(
            QMessageBox.question,
            None, "密钥已保存",
            "密钥已保存到本机，需要重启程序才能生效。\n现在重启吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if ask == QMessageBox.Yes:
            self._relaunch()

    def _relaunch(self):
        """重启自己。

        打包版由临时 PowerShell 脚本等旧进程完全退出、再延迟一小段时间拉起，
        避免新旧实例并发：带 360/火绒 等实时防护的机器上，并发时新进程解压到
        TEMP 的界面组件 dll 来不及放行，会导致 qwindows 平台插件加载失败。
        源码版仍用当前 python 解释器重开脚本。
        """
        try:
            import subprocess, tempfile
            if getattr(sys, 'frozen', False):
                cur = Path(sys.executable)
                ps1 = Path(tempfile.gettempdir()) / ("ss_relaunch_%d.ps1" % os.getpid())
                ps1.write_text(
                    "$ErrorActionPreference='SilentlyContinue'\r\n"
                    "$self = %d\r\n"
                    "while (Get-Process -Id $self -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 300 }\r\n"
                    "Start-Sleep -Milliseconds 800\r\n"
                    "Start-Process -FilePath '%s'\r\n"
                    "Start-Sleep -Milliseconds 500\r\n"
                    "Remove-Item -LiteralPath $MyInvocation.MyCommand.Path -Force\r\n"
                    % (os.getpid(), str(cur).replace("'", "''")),
                    encoding="utf-8-sig")
                ps_exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                      "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
                if not os.path.exists(ps_exe):
                    ps_exe = "powershell"
                subprocess.Popen(
                    [ps_exe, "-NoProfile", "-ExecutionPolicy", "Bypass",
                     "-WindowStyle", "Hidden", "-File", str(ps1)],
                    creationflags=0x08000000,   # CREATE_NO_WINDOW
                    close_fds=True)
            else:
                script = str(Path(__file__).resolve())
                subprocess.Popen([sys.executable, script], cwd=str(Path(script).parent))
        except Exception as e:
            _log_line("自动重启失败: %s" % e)
        self.quit_app()

    def _apply_hotkey(self, hotkey_str):
        from pynput import keyboard
        self._hotkey_str = hotkey_str
        if not hotkey_str:
            self.act_shot.setText("截图 (未设置)")
            self._notice(
                "欢迎使用截图工具",
                "首次使用，请先设置快捷键。\n\n"
                "右键点击右下角托盘图标 → 设置快捷键\n"
                "然后按下你想要的组合键（如 Alt+A）。",
                QMessageBox.Information)
            return
        self._start_listener()
        self.act_shot.setText(f"截图 ({hotkey_str})")
        CONFIG["hotkey"] = hotkey_str
        try:
            (BASE_DIR / "config.json").write_text(
                json.dumps(CONFIG, ensure_ascii=False, indent=2),
                encoding="utf-8")
        except Exception:
            pass

    def _parse_hotkey(self, s):
        return _parse_hotkey_str(s)

    def _start_listener(self):
        """全局热键：在 Windows 钩子层精准吞掉热键，避免字母漏到前台窗口（微信输入框等）。

        pynput 的 on_press 回调返回 False 并不会吞键（见 pynput/_util/win32.py，
        只有 suppress=True 或过滤器里调 suppress_event() 才真正拦截），
        所以这里用 win32_event_filter 钩子，只吞"修饰键齐 + 主键命中"的那一个键。
        """
        from pynput import keyboard

        self._hot_mods, self._hot_key = _parse_hotkey_str(self._hotkey_str)
        self._held_mods = set()
        self._swallowed = set()
        self._hot_pressed = False
        self._last_hot_ts = 0.0

        # 优先用系统级 RegisterHotKey：按键在系统层就被吃掉，
        # 前台程序（CAD 快速看图等）完全收不到 Alt+A，不会弹菜单或切出别的窗口。
        if self._try_native_hotkey():
            self._native_hotkey = True
            try:
                if getattr(self, 'listener', None):
                    self.listener.stop()
                    self.listener = None
            except Exception:
                pass
            return
        self._native_hotkey = False

        vk_main = _vk_of_keytok(self._hot_key)
        mod_vks = [_MOD_VK[m] for m in self._hot_mods if m in _MOD_VK]
        _DOWN = (0x0100, 0x0104)     # WM_KEYDOWN / WM_SYSKEYDOWN
        _UP = (0x0101, 0x0105)       # WM_KEYUP / WM_SYSKEYUP

        def _mods_down():
            """用 GetAsyncKeyState 查修饰键是否真的按着（比事件顺序更可靠）。"""
            if not mod_vks:
                return True
            try:
                u = ctypes.windll.user32
                for v in mod_vks:
                    if not (u.GetAsyncKeyState(v) & 0x8000):
                        return False
                return True
            except Exception:
                return True

        def _filter(msg, data):
            """钩子层过滤：只有"主键 vk 匹配 + 修饰键齐"才吞掉这个键并触发截图。

            注意 suppress_event() 是靠抛 SuppressException 生效的，
            所以这里不能把它包在 except Exception 里，否则等于自己把吞键取消了。
            """
            hit = False
            try:
                if getattr(self, '_hotkey_modal', False):
                    return True     # 正在设置快捷键，什么都不拦也不触发
                if vk_main and getattr(data, "vkCode", -1) == vk_main and _mods_down():
                    hit = True
                    if msg in _DOWN:
                        now = time.time()
                        if not self._hot_pressed and now - self._last_hot_ts >= 0.5:
                            self._last_hot_ts = now
                            self._shot_flag.set()
                            _log_line("热键命中并吞键(vk=0x%02X)" % vk_main)
                        self._hot_pressed = True
                    elif msg in _UP:
                        self._hot_pressed = False
            except Exception:
                hit = False
            if hit:
                self.listener.suppress_event()   # 抛 SuppressException，系统层拦掉这次按键
            return True

        try:
            if hasattr(self, 'listener') and self.listener:
                self.listener.stop()
        except Exception:
            pass

        self.listener = keyboard.Listener(win32_event_filter=_filter)
        self.listener.start()

    def _suspend_listener(self):
        """临时停掉全局热键监听。

        设置快捷键时用：否则在设置窗口里按下和当前相同的组合键，
        会先被全局钩子拦到、直接弹出截图遮罩，根本没法设置。
        """
        self._unregister_native_hotkey()
        try:
            if getattr(self, 'listener', None):
                self.listener.stop()
                self.listener = None
                _log_line("热键监听已暂停（设置快捷键中）")
        except Exception as e:
            _log_line("暂停热键监听失败: %s" % e)

    # ---------- 系统级热键 ----------
    def _on_hotkey_native(self):
        """系统级热键触发（已在主线程，WM_HOTKEY 由 Qt 派发过来）"""
        try:
            if getattr(self, '_hotkey_modal', False):
                return
            now = time.time()
            if now - getattr(self, '_last_hot_ts', 0.0) < 0.5:
                return
            self._last_hot_ts = now
            self._shot_flag.set()
            _log_line("热键命中（系统级 RegisterHotKey）")
        except Exception as e:
            _log_line("系统级热键处理异常: %r" % (e,))

    def _try_native_hotkey(self):
        """注册系统级热键：成功返回 True，冲突/失败返回 False（回退到钩子方案）"""
        try:
            mods = 0
            for m in self._hot_mods:
                mods |= _MOD_FLAGS.get(m, 0)
            vk = _vk_of_keytok(self._hot_key)
            if not vk:
                return False
            if getattr(self, '_native_hk', None) is None:
                self._native_hk = NativeHotkey(self._on_hotkey_native)
            ok = self._native_hk.start(mods, vk)
            _log_line("系统级热键注册%s（mods=0x%X vk=0x%02X）"
                      % ("成功" if ok else "失败（改走钩子）", mods, vk))
            return ok
        except Exception as e:
            _log_line("系统级热键注册异常: %r" % (e,))
            return False

    def _unregister_native_hotkey(self):
        try:
            if getattr(self, '_native_hk', None) is not None:
                self._native_hk.stop()
                _log_line("系统级热键已注销")
        except Exception:
            pass


    def _change_hotkey(self):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel
        from PyQt5.QtCore import Qt
        # 设置期间：全局热键先停、并且让 5 秒看门狗别把它拉起来
        self._hotkey_modal = True
        self._suspend_listener()
        dlg = QDialog(None)
        dlg.setWindowTitle("设置快捷键")
        dlg.setFixedSize(300, 120)
        lay = QVBoxLayout(dlg)
        label = QLabel("请按下新的快捷键组合...")
        label.setAlignment(Qt.AlignCenter)
        lay.addWidget(label)
        got = [False]
        self._capturing_keys = []
        def keyPress(e):
            k = e.key()
            if k in (Qt.Key_Alt, Qt.Key_Control, Qt.Key_Shift, Qt.Key_Meta):
                return
            mods = []
            if e.modifiers() & Qt.ControlModifier: mods.append("<ctrl>")
            if e.modifiers() & Qt.AltModifier: mods.append("<alt>")
            if e.modifiers() & Qt.ShiftModifier: mods.append("<shift>")
            key_name = {Qt.Key_Return: "return", Qt.Key_Tab: "tab", Qt.Key_Escape: "esc",
                        Qt.Key_Space: "space"}.get(k, chr(k).lower())
            hotkey = "+".join(mods + [key_name])
            label.setText(f"新快捷键: {hotkey}")
            got[0] = True
            dlg.accept()
            self._apply_hotkey(hotkey)
        dlg.keyPressEvent = keyPress
        dlg.exec_()
        self._hotkey_modal = False
        if not got[0] and self._hotkey_str:
            # 取消了设置：按原来的快捷键把监听恢复回来
            self._start_listener()
            _log_line("设置快捷键已取消，热键监听已恢复")

    def _check_listener(self):
        # 设置快捷键期间不要自动重启监听，否则又会在弹窗里触发截图
        if getattr(self, '_hotkey_modal', False):
            return
        if getattr(self, '_native_hotkey', False):
            return    # 系统级热键不依赖钩子线程，无需看门狗
        if not self.listener or not self.listener.is_alive():
            print("[快捷键] listener掉线，重启", flush=True)
            self._start_listener()

    def _poll_shot_flag(self):
        """主线程轮询：钩子只负责举旗，真正的截图全在主线程里做。"""
        if not self._shot_flag.is_set():
            return
        self._shot_flag.clear()
        try:
            self._do_capture()
        except Exception as e:
            _log_line("触发截图失败: %s" % e)

    def _modal(self, fn, *args, **kwargs):
        """在所有模态弹窗外面包一层：弹窗开着的时候热键一律不响应。
        否则弹窗会把遮罩挡住，看上去像"截图变灰、只能按 ESC 退出"。"""
        self._modal_depth += 1
        try:
            return fn(*args, **kwargs)
        finally:
            self._modal_depth = max(0, self._modal_depth - 1)

    def _notice(self, title, text, icon=QMessageBox.Warning):
        """非模态提示框：不阻塞、不吞热键，弹着的时候照样能截图。
        关键点是不用 exec_()，否则模态循环会挡住遮罩，出现"变灰只能按 ESC"。"""
        try:
            box = QMessageBox(icon, title, text, QMessageBox.Ok, None)
            box.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            box.setAttribute(Qt.WA_DeleteOnClose, True)
            box.finished.connect(lambda _=0: None)

            def _drop():
                try:
                    if box in self._notices:
                        self._notices.remove(box)
                except Exception:
                    pass
            box.destroyed.connect(lambda *_: _drop())
            self._notices.append(box)
            box.show()
            box.raise_()
            box.activateWindow()
            return box
        except Exception as e:
            _log_line("提示框显示失败: %r" % (e,))
            return None

    def _suspend_old_overlay(self):
        """截图前只做必要的“让路”准备：已经打开的标注窗（AnnotateWindow）一律保持显示，
        多张同时开着照常可见。只收掉它们身上开着的色盘 ——
        色盘是 Qt.Popup，会独占鼠标/键盘抓取，不收掉新遮罩就点不动。"""
        from PyQt5.QtWidgets import QApplication

        def _alive(w):
            try:
                from PyQt5 import sip
                return not sip.isdeleted(w)
            except Exception:
                return True

        wins = []
        try:
            wins = list(getattr(QApplication.instance(), "_annotate_wins", None) or [])
        except Exception:
            wins = []
        for w in wins:
            if not _alive(w):
                continue
            try:
                pop = getattr(w, "color_popup", None)
                if pop is not None and pop.isVisible():
                    pop.hide()
                    pop.close()
            except Exception as e:
                _log_line("收起旧窗色盘失败: %r" % (e,))

        # 上一轮选区遮罩（如果还挂着）收掉，它自己那层没有保留价值
        old = getattr(self, "overlay", None)
        self.overlay = None
        if old is not None and _alive(old) and old.isVisible():
            try:
                old.hide()
                old.deleteLater()
            except Exception as e:
                _log_line("隐藏旧遮罩失败: %r" % (e,))

        try:
            QApplication.processEvents()
        except Exception:
            pass

    def _pin_overlay_on_top(self, w):
        """把新遮罩钉在置顶层最上面：旧标注窗也是置顶窗，靠 SetWindowPos 强制压上去，
        这样点在旧窗区域时落在遮罩上，不会变成拖动旧窗。"""
        try:
            import ctypes
            HWND_TOPMOST = ctypes.c_void_p(-1)
            SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010
            ctypes.windll.user32.SetWindowPos(
                ctypes.c_void_p(int(w.winId())), HWND_TOPMOST, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        except Exception as e:
            _log_line("遮罩置顶失败: %r" % (e,))

    def _do_capture(self):
        if self._modal_depth > 0:
            _log_line("有弹窗打开，忽略本次截图热键")
            return
        self._suspend_old_overlay()
        print("[截图] 触发", flush=True)
        self.overlay = SelectOverlay()
        self.overlay.show()
        self._pin_overlay_on_top(self.overlay)
        try:
            from PyQt5.QtWidgets import QApplication
            QApplication.processEvents()
        except Exception:
            pass
        self.overlay.raise_()
        self.overlay.activateWindow()
        self.overlay.setFocus()

    def quit_app(self):
        _log_line("程序退出（正常关闭）")
        self._unregister_native_hotkey()
        if hasattr(self, 'listener') and self.listener:
            try:
                self.listener.stop()
            except:
                pass
        self.app.quit()


_SINGLETON_HANDLE = None


def _single_instance_guard():
    """保证同一时间只有一个实例在跑。

    多开会同时抢 Alt+A：先启动的那个能注册系统热键，后启动的注册失败就走键盘钩子，
    于是按一次快捷键两个实例一起响应、各弹一个遮罩，画面和焦点就乱了
    （表现就是"第二次启动后截图前会先切到别的窗口"）。
    第二个实例在这里直接退出，并把已运行的实例唤到前台。
    """
    global _SINGLETON_HANDLE
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        kernel32.GetLastError.restype = ctypes.c_ulong
        handle = kernel32.CreateMutexW(None, False, "JianJieScreenshot_SingleInstance_v1")
        if not handle:
            return True          # 建不了互斥体就不拦，保证程序能用
        _SINGLETON_HANDLE = handle
        if kernel32.GetLastError() == 183:      # ERROR_ALREADY_EXISTS
            return False
        return True
    except Exception:
        return True


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SpeedScreenshot")
    if not _single_instance_guard():
        _log_line("已有实例在运行，本次启动直接退出（单实例保护）")
        print("[启动] 已有实例在运行，退出", flush=True)
        return
    m = MainApp(app)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()






