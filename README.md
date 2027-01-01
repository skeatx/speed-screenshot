# 快速截图 · Speed Screenshot

**轻量 Windows 截图标注工具，为设计、审图这类高频场景而做。**

**English** — Speed Screenshot is a lightweight Windows screenshot and annotation tool built for design and drawing review. One shortcut starts it off — select, draw, annotate, save, with no menus to dig through; any line can be clicked, moved, or deleted. It also pins reference images on screen, rotates, mirrors, recolors, and composites captures into one image, quick Photoshop-style assembly. Voice input turns speech into text and translates it to English in one click. No installation, runs from a single file, updates itself in-app.

快捷键一按就开始，选区、画线、标注、保存一路顺手，不必翻菜单；线条能点选、拖动、删除。它还能把图钉在屏幕上对照，旋转、镜像、改色，多张画面直接拼成一张，像 PS 那样快速出效果。另有语音输入，说话转文字，一键译成英文。

---

## 下载 / Download

- Releases — https://github.com/skeatx/speed-screenshot/releases/latest
- 国内加速镜像 Mirror — `https://gh-proxy.com/` + 上面的 Releases 地址

下载后改名为 `快速截图.exe` 放在固定文件夹，双击即用，无需安装。Rename the downloaded file to `快速截图.exe` and keep it in a fixed folder; double-click to run.

## 功能 / Features

- **快捷键起手，不翻菜单** — 全局注册的快捷键，CAD 全屏下也能触发；组合可在软件内自定义。No menus to dig through; the shortcut is system-level and can be customized.
- **手绘标注像纸笔** — 线条按运笔快慢变化粗细；画好的线点一下即选中，可拖动、可删除。Pen-like strokes that vary with speed; click a line to select, drag it, or delete it.
- **像 PS 一样快速拼图** — 钉在屏幕上对照、旋转、镜像、改色，多张画面合成一张。Pin on screen, rotate, mirror, recolor, composite.
- **看懂 CAD 图纸** — 黑白图纸截图自动反色，双屏拼图、微信黑屏补漏。Auto-inverts B/W drawing captures; multi-monitor stitching.
- **语音输入与英文翻译** — 说话转文字，一键译成英文。Voice to text, one-click English translation.
- **免安装、自动升级** — 单文件运行，启动后自动检查新版，确认后更新重启。Portable single file, self-updating with confirmation.

## 自动更新 / Auto-update

启动 20 秒后检查一次，之后每 6 小时一次。版本清单 / Manifest: `https://cdn.jsdelivr.net/gh/skeatx/speed-screenshot@main/version.json`

```json
{
  "version": "1.6.2",
  "notes": "更新说明",
  "exe": "https://github.com/skeatx/speed-screenshot/releases/download/v1.6.2/SpeedScreenshot.exe",
  "mirror": "https://gh-proxy.com/https://github.com/skeatx/speed-screenshot/releases/download/v1.6.2/SpeedScreenshot.exe",
  "sha256": "<安装包 sha256>",
  "releasedAt": "2027-01-01 19:54",
  "sizeMB": 54.6
}
```

发现新版会弹窗，**必须确认才下载替换**，不会静默改动。下载按「主地址 → 镜像」逐个尝试，每一步都校验 `sha256`，不符就换下一个地址。

## 从源码运行 / Build from source

Python 3.11 + `PyQt5`、`sounddevice`、`requests`，同目录放 `config.json`。

```
python screenshot.py

py -3.11 -m PyInstaller --noconfirm --noconsole --onefile --name "快速截图" --collect-all sounddevice screenshot.py
```

## 注意 / Notes

`config.json` 存放语音与翻译服务的密钥，**不要提交**（已在 `.gitignore` 中）。发布包只带 exe；第一次分发时连同 `config.json` 一起拷贝。

`config.json` holds API keys for speech and translation services — never commit it.
