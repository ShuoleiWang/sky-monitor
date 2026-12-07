"""The Settings page: site, cameras (tested and outlined on their own picture), tolerance, reminders, sharing.

Self-contained like the status page; it reads ``/api/settings`` and saves to it, and tests a
camera through ``/api/settings/camera``.  Served to the observatory computer only.
"""

from __future__ import annotations

import json

from .config import CLOUD_TOLERANCE, THIN_CLOUD_TOLERANCE

_TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "docTitle": "Sky Monitor settings",
        "title": "Settings",
        "back": "Sky Monitor",
        "version": "Version {v}",
        "loading": "Reading the settings…",
        "loadFailed": "The settings cannot be read",
        "loadRetry": "Try again",
        "pending": "Saved settings wait until the roof's answer is “closed”: software is reading the safety device.",
        "welcomeTitle": "Welcome to Sky Monitor",
        "welcomeText": "Three steps, and it watches the sky for you and tells you when the roof may open.",
        "step1": "Observatory",
        "step2": "Camera",
        "step3": "Reminders",
        "welcomeSave": "Then press Save.",
        "siteTitle": "Observatory",
        "siteName": "Name",
        "siteNamePh": "My observatory",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "latPh": "26.70 or 26°42′N",
        "lonPh": "100.03 or 100°01′48″E",
        "storedAs": "= {v}°",
        "notUnderstood": "not understood",
        "bothOrNeither": "Give both latitude and longitude, or neither.",
        "siteHint": "Decimal degrees, or degrees, minutes and seconds with N/S/E/W: both work. They give the Sun and Moon and tonight's forecast. They stay on this computer; the forecast sources get them rounded to about 1 km.",
        "camerasTitle": "Cameras",
        "noCameras": "No camera yet: add the one that sees your sky.",
        "addCamera": "Add a camera",
        "edit": "Edit",
        "typeStream": "Video stream (RTSP/HTTP)",
        "typeSnapshot": "Snapshot URL",
        "typeFile": "Picture file",
        "kindStream": "Video stream",
        "kindSnapshot": "Snapshot",
        "kindFile": "Picture file",
        "badgeNew": "New",
        "badgeEdited": "Edited",
        "outlineWhole": "whole picture",
        "outlineRect": "sky area",
        "outlineCircle": "round sky",
        "outlineIgnore": "ignore boxes: {n}",
        "camerasFoot": "Changes to the cameras are written when you press Save.",
        "editorAdd": "Add a camera",
        "editorEdit": "Edit camera",
        "name": "Name",
        "nameHint": "Letters, digits, - and _ (it names the camera's files).",
        "nameRename": "Renaming starts its learning over.",
        "nameInvalid": "Use letters, digits, - and _, starting with a letter or digit; at most 40.",
        "nameTaken": "Another camera already has this name.",
        "type": "Type",
        "address": "Address",
        "path": "Picture or folder",
        "addressMissing": "Enter the camera's address.",
        "snapshotHttp": "A snapshot address starts with http:// or https://.",
        "hikvision": "Hikvision",
        "dahua": "Dahua",
        "hintMain": "Use the main stream, not a low-bitrate sub-stream: faint stars are what compression drops first.",
        "hintVar": "Write ${NAME} for the password to take it from the environment variable NAME; it then stays out of the settings file.",
        "hintSnapshot": "An address that returns the latest picture, such as an all-sky camera's image.jpg.",
        "hintFile": "A picture another program keeps up to date, or a folder (its newest picture). A relative path starts at the settings file's folder.",
        "look": "Look through the camera",
        "lookAgain": "Look again",
        "looking": "Looking through the camera… about 5–10 s",
        "found": "{n} point sources found",
        "foundGuide": "A clear night shows dozens to hundreds. By day or under cloud there are few, which is fine for setting up.",
        "lookFacts": "{w} × {h} · {frames} frames · {s} s",
        "lookFactsOne": "{w} × {h} · one picture",
        "lookFailed": "No picture from the camera",
        "hint401": "The camera or recorder refused the user name or password.",
        "hint404": "Check the channel path; or the recorder refuses this stream (too many viewers, or the stream is off).",
        "hintNet": "Check the address and the network: the IP address, the port, and that this computer reaches the camera.",
        "hintFfmpeg": "ffmpeg is missing: install it and put it on PATH, or run pip install sky-monitor[ffmpeg].",
        "hintNotSnapshot": "This address streams video: choose Video stream.",
        "hintBadUrl": "A snapshot address starts with http:// or https://.",
        "hintDecode": "What came back is not a picture.",
        "hintNoFile": "Check the path: the picture or folder cannot be read, or the folder holds no picture.",
        "hintVarMissing": "Sky Monitor does not see this environment variable: set it for the program, or type the password into the address.",
        "outline": "Sky outline",
        "toolRect": "Sky area",
        "toolCircle": "Round sky",
        "toolIgnore": "Ignore box",
        "toolsLabel": "Drawing tool",
        "toolRectHint": "Drag a rectangle around the part of the picture that shows sky.",
        "toolCircleHint": "For an all-sky lens: drag from the centre of the sky circle outwards.",
        "toolIgnoreHint": "Drag a box over a timestamp, a logo, a lamp or the roof's edge; add as many as needed.",
        "wholePicture": "Whole picture",
        "clearIgnore": "Clear ignore boxes",
        "removeBox": "Remove this ignore box",
        "counted": "{n} of {total} point sources are in the sky",
        "noPicture": "Look through the camera to see its picture here, then draw where its sky is.",
        "previewNote": "The monitor's last picture from this camera; look through the camera to count its point sources.",
        "otherNote": "These settings from the file stay as they are: {keys}.",
        "remove": "Remove camera",
        "removeTitle": "Remove the camera “{name}”?",
        "removeNote": "It leaves the settings when you press Save.",
        "cancel": "Cancel",
        "done": "Done",
        "decisionTitle": "Decision",
        "tolerance": "Cloud tolerance",
        "lenient": "Lenient",
        "standard": "Standard",
        "strict": "Strict",
        "toleranceLine": "The roof may open when stars show over {open} % of the sky on average during the wait. Thin cloud, below {thin} % of a clear night's stars, keeps it closed.",
        "toleranceNote": "A few passing clouds never block the roof; a cloudy look starts the wait again.",
        "remindersTitle": "Reminders",
        "onClear": "When the roof may open",
        "onClearLost": "When it should close again",
        "repeatBefore": "Repeat every",
        "repeatAfter": "minutes until Read or Roof opened",
        "repeatNote": "0 = only once",
        "repeatAria": "Minutes between repeated reminders",
        "repeatInvalid": "Use 0 to 1440 minutes.",
        "onCameraLost": "When a camera has delivered nothing for 30 minutes while it is dark, and when it is back",
        "pushTitle": "WeChat push",
        "pushOn": "On · {service}",
        "pushOff": "Not set up",
        "pushSetUp": "Set up",
        "pushChange": "Change",
        "pushTurnOff": "Turn off",
        "pushService": "Service",
        "wxpusher": "WxPusher (recommended)",
        "serverchan": "Server酱",
        "pushToken": "Token",
        "tokenPh": "SPT_…",
        "sendKeyPh": "SendKey",
        "wxSteps": "At {link}, scan the QR code under 极简推送 SPT with WeChat, follow the account, and copy the token that starts with SPT_.",
        "scSteps": "Paste the SendKey of your Server酱 account.",
        "pushSaveTest": "Save and send a test",
        "pushSaved": "Saved. A test push is on its way to WeChat.",
        "pushOffSaved": "WeChat push is off.",
        "pushFailed": "Saved, but the test push was not delivered: ",
        "pushError": "Not saved: ",
        "pushNow": "WeChat push is saved at once, without Save.",
        "pushMissing": "Paste the token first: one word, no spaces.",
        "mailTitle": "Mail",
        "mailOn": "Remind by mail",
        "provider": "Mailbox",
        "providerOther": "Other",
        "host": "SMTP server",
        "port": "Port",
        "security": "Security",
        "secNone": "None",
        "mailUser": "Address",
        "mailUserPh": "you@example.com",
        "mailPass": "Password",
        "mailPassPh": "or authorisation code",
        "mailPassStored": "stored",
        "mailTo": "Send to",
        "mailToPh": "the address above",
        "mailHint": "QQ and 163 mail need the SMTP authorisation code from the mailbox's settings, not the login password; Gmail needs an app password. Several recipients: separate them with commas.",
        "mailNeeds": "Mail needs the server and an address.",
        "testReminder": "Send a test reminder",
        "testUnsaved": "Save first: the test uses the settings in use.",
        "testPending": "Until the saved settings apply, the test uses the previous ones.",
        "testNone": "No reminder is on yet: set up WeChat push or mail.",
        "testMailOk": "Mail sent.",
        "testMailFailed": "Mail failed: ",
        "testPushOk": "WeChat push sent.",
        "testPushFailed": "WeChat push failed: ",
        "sending": "Sending…",
        "shareTitle": "Sharing",
        "shareLan": "Other computers on this network may view the page (read-only)",
        "shareNote": "The switch applies after Save. Settings open on this computer only.",
        "code": "Control code",
        "codeSet": "set",
        "codeUnset": "not set",
        "codeSetUp": "Set…",
        "codeChange": "Change…",
        "codeClear": "Remove",
        "codeNote": "The page's buttons on other computers need it. It travels unencrypted (plain HTTP): give it a code of its own, not a password. Saved at once.",
        "codeHint": "4–32 letters or digits.",
        "codeInvalid": "Use 4–32 letters or digits.",
        "codeSaved": "Control code saved.",
        "codeCleared": "Control code removed: the buttons work on this computer only.",
        "ok": "OK",
        "save": "Save",
        "saving": "Saving…",
        "unsaved": "Unsaved changes",
        "clean": "No unsaved changes",
        "savedNow": "Saved — Sky Monitor is starting over with the new settings…",
        "savedDeferred": "Saved. Software is reading the safety device while the roof may be open, so the new settings apply once the roof's answer is “closed”.",
        "savedRestart": "Saved. Restart Sky Monitor to use the new settings.",
        "noReturn": "Sky Monitor did not come back; see sky-monitor.log in its data folder.",
        "saveFailed": "Not saved: ",
        "saveOffline": "Sky Monitor does not answer: ",
        "cameraLabel": "camera “{name}”",
    },
    "zh": {
        "docTitle": "Sky Monitor 设置",
        "title": "设置",
        "back": "Sky Monitor",
        "version": "版本 {v}",
        "loading": "正在读取设置…",
        "loadFailed": "读不出设置",
        "loadRetry": "重试",
        "pending": "新设置已保存，正等屋顶的判定为“关闭”后生效：有软件正在读取安全设备。",
        "welcomeTitle": "欢迎使用 Sky Monitor",
        "welcomeText": "三步设好，它就会替你盯着天空，可以开顶时提醒你。",
        "step1": "观测站",
        "step2": "相机",
        "step3": "提醒",
        "welcomeSave": "最后点“保存”。",
        "siteTitle": "观测站",
        "siteName": "名称",
        "siteNamePh": "我的观测站",
        "latitude": "纬度",
        "longitude": "经度",
        "latPh": "26.70 或 北纬26°42′",
        "lonPh": "100.03 或 东经100°01′48″",
        "storedAs": "= {v}°",
        "notUnderstood": "无法识别",
        "bothOrNeither": "纬度和经度要么都填，要么都不填。",
        "siteHint": "十进制度数和度分秒都可以，带 N/S/E/W 或“北纬/东经”也行。用来计算太阳、月亮和今夜的天气预报。坐标只保存在这台电脑上，发给预报来源时取整到约 1 公里。",
        "camerasTitle": "相机",
        "noCameras": "还没有相机：添加能拍到天空的那一台。",
        "addCamera": "添加相机",
        "edit": "编辑",
        "typeStream": "视频流（RTSP/HTTP）",
        "typeSnapshot": "快照地址",
        "typeFile": "图片文件",
        "kindStream": "视频流",
        "kindSnapshot": "快照",
        "kindFile": "图片文件",
        "badgeNew": "新增",
        "badgeEdited": "已修改",
        "outlineWhole": "整幅画面",
        "outlineRect": "天空区域",
        "outlineCircle": "圆形天空",
        "outlineIgnore": "忽略框 {n} 个",
        "camerasFoot": "相机的修改在点“保存”后写入。",
        "editorAdd": "添加相机",
        "editorEdit": "编辑相机",
        "name": "名称",
        "nameHint": "只能用字母、数字、- 和 _（用作这台相机的文件名）。",
        "nameRename": "改名后，这台相机的学习会从头开始。",
        "nameInvalid": "请用字母、数字、- 和 _，以字母或数字开头，最多 40 个字符。",
        "nameTaken": "已有相机叫这个名字。",
        "type": "类型",
        "address": "地址",
        "path": "图片或文件夹",
        "addressMissing": "请填写相机地址。",
        "snapshotHttp": "快照地址以 http:// 或 https:// 开头。",
        "hikvision": "海康威视",
        "dahua": "大华",
        "hintMain": "请用主码流，不要用低码率的子码流：压缩最先丢掉的就是暗星。",
        "hintVar": "密码写成 ${NAME} 时，取自环境变量 NAME，不会写进设置文件。",
        "hintSnapshot": "返回最新一张图片的地址，比如全天相机的 image.jpg。",
        "hintFile": "由其他程序不断更新的图片，或一个文件夹（取其中最新的图片）。相对路径从设置文件所在的文件夹算起。",
        "look": "试拍一张",
        "lookAgain": "再拍一张",
        "looking": "正在从相机取画面…约 5–10 秒",
        "found": "找到 {n} 个点源",
        "foundGuide": "晴夜通常有几十到几百个；白天或有云时很少，不影响现在设置。",
        "lookFacts": "{w} × {h} · {frames} 帧 · {s} 秒",
        "lookFactsOne": "{w} × {h} · 单张画面",
        "lookFailed": "没有取到画面",
        "hint401": "相机或录像机不接受这个用户名或密码。",
        "hint404": "检查通道路径；也可能是录像机拒绝了这路码流（观看的路数太多，或这路码流没有开）。",
        "hintNet": "检查地址和网络：IP、端口，以及这台电脑能否连到相机。",
        "hintFfmpeg": "缺少 ffmpeg：安装后加入 PATH，或运行 pip install sky-monitor[ffmpeg]。",
        "hintNotSnapshot": "这个地址是视频流：请选“视频流”。",
        "hintBadUrl": "快照地址以 http:// 或 https:// 开头。",
        "hintDecode": "返回的内容不是图片。",
        "hintNoFile": "检查路径：图片或文件夹读不到，或者文件夹里没有图片。",
        "hintVarMissing": "Sky Monitor 读不到这个环境变量：请为程序设置它，或者直接把密码写进地址。",
        "outline": "天空范围",
        "toolRect": "天空区域",
        "toolCircle": "圆形天空",
        "toolIgnore": "忽略框",
        "toolsLabel": "画图工具",
        "toolRectHint": "在画面上拖出一个矩形，框住拍到天空的部分。",
        "toolCircleHint": "全天镜头：从天空圆的圆心向外拖。",
        "toolIgnoreHint": "拖框盖住时间戳、台标、灯或屋顶边缘，可以画多个。",
        "wholePicture": "整幅画面",
        "clearIgnore": "清除忽略框",
        "removeBox": "删除这个忽略框",
        "counted": "{total} 个点源中有 {n} 个在天空范围内",
        "noPicture": "先试拍一张，画面会显示在这里，再画出天空在哪里。",
        "previewNote": "这是监测程序最近一次拍到的画面；试拍一张即可数出点源。",
        "otherNote": "设置文件里的这些项保持不变：{keys}。",
        "remove": "删除相机",
        "removeTitle": "删除相机“{name}”？",
        "removeNote": "点“保存”后从设置中移除。",
        "cancel": "取消",
        "done": "完成",
        "decisionTitle": "判定",
        "tolerance": "对云的容忍度",
        "lenient": "宽松",
        "standard": "标准",
        "strict": "严格",
        "toleranceLine": "等待期间平均 {open}% 以上的天空有星，才可以开顶；星数不到晴夜的 {thin}%（薄云）时保持关闭。",
        "toleranceNote": "零星飘过的云不会挡住开顶；看到一次多云，等待就重新计时。",
        "remindersTitle": "提醒",
        "onClear": "可以开顶时",
        "onClearLost": "需要再关顶时",
        "repeatBefore": "每",
        "repeatAfter": "分钟重复一次，直到点了“已读”或“已开顶”",
        "repeatNote": "0 表示只提醒一次",
        "repeatAria": "重复提醒的间隔（分钟）",
        "repeatInvalid": "请填 0–1440 分钟。",
        "onCameraLost": "天黑后某台相机 30 分钟没有画面时，以及恢复时",
        "pushTitle": "微信推送",
        "pushOn": "已开启 · {service}",
        "pushOff": "还没有设置",
        "pushSetUp": "设置",
        "pushChange": "更换",
        "pushTurnOff": "关闭",
        "pushService": "服务",
        "wxpusher": "WxPusher（推荐）",
        "serverchan": "Server酱",
        "pushToken": "令牌",
        "tokenPh": "SPT_…",
        "sendKeyPh": "SendKey",
        "wxSteps": "打开 {link}，用微信扫“极简推送 SPT”下的二维码并关注公众号，再复制以 SPT_ 开头的令牌粘贴到这里。",
        "scSteps": "粘贴你的 Server酱 SendKey。",
        "pushSaveTest": "保存并发送测试",
        "pushSaved": "已保存，测试推送已发出，请看微信。",
        "pushOffSaved": "微信推送已关闭。",
        "pushFailed": "已保存，但测试推送没有发出：",
        "pushError": "没有保存：",
        "pushNow": "微信推送立即生效，不需要再点“保存”。",
        "pushMissing": "请先粘贴令牌：一串字符，不含空格。",
        "mailTitle": "邮件",
        "mailOn": "用邮件提醒",
        "provider": "邮箱",
        "providerOther": "其他",
        "host": "SMTP 服务器",
        "port": "端口",
        "security": "加密方式",
        "secNone": "不加密",
        "mailUser": "邮箱地址",
        "mailUserPh": "you@qq.com",
        "mailPass": "授权码/密码",
        "mailPassPh": "SMTP 授权码",
        "mailPassStored": "已保存",
        "mailTo": "收件人",
        "mailToPh": "默认发给上面的地址",
        "mailHint": "QQ、163 邮箱要填在邮箱设置里开启 SMTP 后得到的授权码，不是登录密码；Gmail 要用应用专用密码。多个收件人用逗号分隔。",
        "mailNeeds": "开启邮件需要填写服务器和邮箱地址。",
        "testReminder": "发送测试提醒",
        "testUnsaved": "请先保存：测试用的是正在生效的设置。",
        "testPending": "新设置生效前，测试仍用之前的设置。",
        "testNone": "还没有开启任何提醒：请先设置微信推送或邮件。",
        "testMailOk": "邮件已发出。",
        "testMailFailed": "邮件发送失败：",
        "testPushOk": "微信推送已发出。",
        "testPushFailed": "微信推送失败：",
        "sending": "发送中…",
        "shareTitle": "共享",
        "shareLan": "允许同一网络的其他电脑查看本页（只读）",
        "shareNote": "这个开关点“保存”后生效。设置页只能在本机打开。",
        "code": "控制口令",
        "codeSet": "已设置",
        "codeUnset": "未设置",
        "codeSetUp": "设置…",
        "codeChange": "更改…",
        "codeClear": "清除",
        "codeNote": "其他电脑上使用本页的按钮时要输入它。它以明文（HTTP）传输：请单独设一个，不要用你的密码。立即生效。",
        "codeHint": "4–32 位字母或数字。",
        "codeInvalid": "口令需为 4–32 位字母或数字。",
        "codeSaved": "控制口令已保存。",
        "codeCleared": "已清除控制口令：按钮只能在本机使用。",
        "ok": "确定",
        "save": "保存",
        "saving": "正在保存…",
        "unsaved": "有未保存的更改",
        "clean": "没有未保存的更改",
        "savedNow": "已保存——Sky Monitor 正在用新设置重新开始…",
        "savedDeferred": "已保存。有软件正在读取安全设备，屋顶可能开着，新设置要等判定为“关闭”后才生效。",
        "savedRestart": "已保存。重启 Sky Monitor 后生效。",
        "noReturn": "Sky Monitor 没有重新启动起来；请查看它数据文件夹里的 sky-monitor.log。",
        "saveFailed": "没有保存：",
        "saveOffline": "Sky Monitor 没有响应：",
        "cameraLabel": "相机“{name}”",
    },
}

_PAGE = r"""<!doctype html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__TITLE__</title>
<style>
  :root {
    --bg: #f5f5f7; --card: rgba(255, 255, 255, 0.82); --card-solid: #ffffff; --line: rgba(0, 0, 0, 0.07);
    --text: #1d1d1f; --muted: #6e6e73; --faint: #a1a1a6;
    --blue: #0071e3; --green: #34c759; --red: #ff3b30; --orange: #ff9f0a; --gray: #8e8e93;
    --shadow: 0 10px 40px rgba(0, 0, 0, 0.07), 0 1px 2px rgba(0, 0, 0, 0.04);
    --fill: rgba(118, 118, 128, 0.12); --switch-off: rgba(120, 120, 128, 0.18); --seg-on: #ffffff;
    --hover: rgba(0, 0, 0, 0.03);
    --mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #000000; --card: rgba(28, 28, 30, 0.86); --card-solid: #1c1c1e; --line: rgba(255, 255, 255, 0.09);
      --text: #f5f5f7; --muted: #98989d; --faint: #636366;
      --blue: #0a84ff; --green: #30d158; --red: #ff453a; --orange: #ffa033; --gray: #8e8e93;
      --shadow: 0 10px 40px rgba(0, 0, 0, 0.5), 0 1px 2px rgba(0, 0, 0, 0.4);
      --fill: rgba(118, 118, 128, 0.24); --switch-off: rgba(120, 120, 128, 0.32); --seg-on: #636366;
      --hover: rgba(255, 255, 255, 0.04);
    }
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  html { -webkit-text-size-adjust: 100%; scroll-padding-top: 76px; scroll-padding-bottom: 96px; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "PingFang SC", "Helvetica Neue",
      "Hiragino Sans GB", "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 15px; line-height: 1.45; -webkit-font-smoothing: antialiased;
  }
  body.locked { overflow: hidden; }
  a { color: var(--blue); }
  :focus { outline: none; }
  :focus-visible { outline: 3px solid color-mix(in srgb, var(--blue) 55%, transparent); outline-offset: 2px; }
  header {
    position: sticky; top: 0; z-index: 10; backdrop-filter: saturate(180%) blur(20px); -webkit-backdrop-filter: saturate(180%) blur(20px);
    background: color-mix(in srgb, var(--bg) 72%, transparent); border-bottom: 1px solid var(--line);
  }
  .bar { max-width: 760px; margin: 0 auto; padding: 12px 24px; min-height: 52px; display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px; }
  .back { justify-self: start; display: inline-flex; align-items: center; gap: 7px; color: var(--blue); text-decoration: none; font-size: 16px; font-weight: 500; border-radius: 8px; }
  .back svg { width: 11px; height: 19px; flex: none; }
  .bar-title { font-size: 17px; font-weight: 600; letter-spacing: -0.01em; opacity: 0; transition: opacity 0.2s ease; }
  .bar-title.shown { opacity: 1; }
  .version { justify-self: end; color: var(--faint); font-size: 12.5px; font-variant-numeric: tabular-nums; white-space: nowrap; }
  main { max-width: 760px; margin: 0 auto; padding: 14px 24px 132px; }
  h1.large { font-size: 34px; font-weight: 700; letter-spacing: -0.025em; line-height: 1.15; margin: 10px 4px 4px; }
  .card { background: var(--card); backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px); border: 1px solid var(--line);
    border-radius: 22px; box-shadow: var(--shadow); }
  .notice { display: flex; align-items: center; gap: 12px; margin-top: 18px; padding: 18px 22px; color: var(--muted); }
  .notice.error { flex-direction: column; align-items: flex-start; color: var(--text); }
  .notice.error b { color: var(--red); }
  .banner { display: flex; align-items: center; gap: 10px; margin-top: 18px; padding: 12px 16px; border-radius: 14px;
    background: color-mix(in srgb, var(--orange) 15%, transparent); font-size: 14px; }
  .banner .pdot { flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--orange); }

  .welcome { margin-top: 18px; padding: 22px 24px 20px;
    background: linear-gradient(135deg, color-mix(in srgb, var(--blue) 16%, transparent), transparent 62%), var(--card); }
  .welcome h2 { margin: 0; font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
  .welcome p { margin: 6px 0 0; color: var(--muted); }
  .steps { list-style: none; margin: 18px 0 0; padding: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .steps li { display: flex; align-items: center; gap: 8px; }
  .steps li + li::before { content: ""; width: 26px; height: 2px; border-radius: 1px; background: color-mix(in srgb, var(--text) 14%, transparent); }
  .step { display: inline-flex; align-items: center; gap: 10px; padding: 7px 16px 7px 7px; border-radius: 999px; font-size: 15px;
    background: var(--card-solid); color: var(--text); box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1); }
  .step .tick { width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; font-size: 13px; font-weight: 700;
    color: var(--muted); background: var(--fill); transition: background 0.3s ease, color 0.3s ease; }
  .step.done .tick { background: var(--green); color: #fff; }
  .welcome .then { margin-top: 14px; font-size: 13px; }

  .sec { margin-top: 34px; }
  .sec > h2 { display: flex; align-items: center; gap: 10px; margin: 0 4px 10px; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }
  .icon { flex: none; width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center; color: #fff; }
  .icon svg { width: 18px; height: 18px; }
  .icon.site { background: linear-gradient(180deg, #3d9cff, #0a6cff); }
  .icon.cams { background: linear-gradient(180deg, #98989d, #636366); }
  .icon.decide { background: linear-gradient(180deg, #ffb340, #ff8a00); }
  .icon.remind { background: linear-gradient(180deg, #ff5f57, #e5281e); }
  .icon.share { background: linear-gradient(180deg, #4cd964, #28b446); }
  h3.sub { margin: 22px 4px 8px; font-size: 13px; font-weight: 600; color: var(--muted); }
  .group { background: var(--card); backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px); border: 1px solid var(--line);
    border-radius: 16px; box-shadow: var(--shadow); overflow: hidden; }
  .row { position: relative; display: flex; align-items: center; gap: 12px; min-height: 50px; padding: 10px 18px; }
  /* Inset separators like iOS; the first row's line falls outside the group and is clipped. */
  .row::before { content: ""; position: absolute; top: -1px; left: 18px; right: 0; height: 1px; background: var(--line); }
  .row > .label { flex: 0 1 auto; max-width: 48%; }
  .row > .label.grow { flex: 1 1 auto; max-width: none; min-width: 0; }
  .row .sub { display: block; color: var(--muted); font-size: 13px; }
  .row > .control { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; justify-content: flex-end; gap: 8px; }
  .row:has(:focus-visible) { background: color-mix(in srgb, var(--blue) 5%, transparent); }
  .row:has([aria-invalid="true"]) { box-shadow: inset 3px 0 0 var(--red); }
  .row.column { flex-direction: column; align-items: stretch; gap: 10px; padding: 14px 18px 16px; }
  .row.column:has(:focus-visible) { background: none; }
  .row.stack { flex-direction: column; align-items: stretch; gap: 2px; padding: 10px 18px 8px; }
  .row.stack .text { text-align: left; }
  .row.explain { min-height: 0; padding: 10px 18px 12px; color: var(--muted); font-size: 13.5px; }
  .row.off > .label { opacity: 0.45; }
  .text { flex: 1 1 auto; min-width: 0; width: 100%; font: inherit; color: var(--text); background: transparent; border: 0; padding: 4px 0;
    text-align: right; outline: none; }
  .text::placeholder { color: var(--faint); }
  .text[aria-invalid="true"] { color: var(--red); }
  .mono { font-family: var(--mono); font-size: 13.5px; }
  .after { flex: none; color: var(--muted); font-size: 13px; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .after.warn, .warn { color: var(--orange); }
  .num { width: 66px; font: inherit; text-align: center; padding: 4px 6px; margin: 0 4px; border-radius: 8px; border: 1px solid var(--line);
    background: var(--fill); color: var(--text); }
  .num[aria-invalid="true"] { border-color: var(--red); color: var(--red); }
  .foot { margin: 8px 18px 0; color: var(--muted); font-size: 13px; line-height: 1.5; }
  .foot .warn { display: block; margin-bottom: 4px; }
  .note { color: var(--muted); font-size: 13px; }
  .good { color: var(--green); }
  .bad { color: var(--red); }

  .switch { -webkit-appearance: none; appearance: none; flex: none; position: relative; width: 51px; height: 31px; margin: 0;
    border-radius: 999px; background: var(--switch-off); cursor: pointer; transition: background 0.25s ease; }
  .switch::after { content: ""; position: absolute; top: 2px; left: 2px; width: 27px; height: 27px; border-radius: 50%; background: #fff;
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.15), 0 1px 1px rgba(0, 0, 0, 0.16); transition: transform 0.25s cubic-bezier(.3, .7, .4, 1); }
  .switch:checked { background: var(--green); }
  .switch:checked::after { transform: translateX(20px); }
  .switch:disabled { opacity: 0.45; cursor: default; }

  .seg { display: inline-flex; max-width: 100%; padding: 2px; gap: 2px; border-radius: 9px; background: var(--fill); }
  .seg label { position: relative; display: flex; flex: 1 1 auto; }
  .seg input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
  /* A label wraps (between words, not inside Chinese ones) only where the row is too narrow for it. */
  .seg span { flex: 1; display: flex; align-items: center; justify-content: center; padding: 6px 14px; border-radius: 7px;
    font-size: 13px; font-weight: 500; text-align: center; word-break: keep-all; transition: background 0.2s ease, box-shadow 0.2s ease; }
  .seg input:checked + span { background: var(--seg-on); font-weight: 600; box-shadow: 0 3px 8px rgba(0, 0, 0, 0.12), 0 3px 1px rgba(0, 0, 0, 0.04); }
  .seg input:focus-visible + span { outline: 3px solid color-mix(in srgb, var(--blue) 55%, transparent); outline-offset: 1px; }

  button { font: inherit; font-weight: 600; font-size: 15px; padding: 10px 20px; border-radius: 999px; border: 0; cursor: pointer;
    transition: transform 0.08s ease, filter 0.15s ease, opacity 0.2s ease; color: white; background: var(--blue); }
  button:hover { filter: brightness(1.08); }
  button:active { transform: scale(0.97); }
  button:disabled { opacity: 0.35; cursor: default; filter: none; transform: none; }
  button.tinted { background: color-mix(in srgb, var(--blue) 14%, transparent); color: var(--blue); }
  button.plain { background: color-mix(in srgb, var(--text) 7%, transparent); color: var(--text); }
  button.danger { background: color-mix(in srgb, var(--red) 12%, transparent); color: var(--red); }
  button.small { padding: 6px 14px; font-size: 13px; }

  .cam { cursor: pointer; gap: 14px; padding: 12px 18px; }
  .cam::before { left: 128px; }
  .cam:hover { background: var(--hover); }
  .cam.invalid { box-shadow: inset 3px 0 0 var(--red); }
  .thumb { flex: none; position: relative; width: 96px; height: 54px; border-radius: 10px; overflow: hidden; background: #0b0b0d;
    display: grid; place-items: center; color: #636366; }
  .thumb img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }
  .thumb svg { width: 24px; height: 24px; }
  .cam .info { flex: 1 1 auto; min-width: 0; }
  .cam .name { display: flex; align-items: center; gap: 8px; font-weight: 600; }
  .cam .addr { color: var(--muted); font-family: var(--mono); font-size: 12.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .cam .meta { color: var(--muted); font-size: 12.5px; }
  .cam .err { color: var(--red); font-size: 12.5px; }
  .tag { font-size: 11px; font-weight: 600; padding: 1px 8px; border-radius: 999px; color: var(--orange);
    background: color-mix(in srgb, var(--orange) 16%, transparent); }
  .tag.new { color: var(--blue); background: color-mix(in srgb, var(--blue) 14%, transparent); }
  .row.empty { color: var(--muted); }
  .row.add-row { padding: 0; }
  button.add { width: 100%; display: flex; align-items: center; gap: 12px; padding: 13px 18px; border-radius: 0; background: transparent;
    color: var(--blue); font-weight: 500; text-align: left; }
  button.add:hover { filter: none; background: var(--hover); }
  button.add:active { transform: none; }
  .plus { flex: none; width: 22px; height: 22px; border-radius: 50%; background: var(--blue); color: #fff; display: grid; place-items: center;
    font-size: 17px; line-height: 1; font-weight: 600; }

  .testline { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin: 18px 4px 0; }
  .results p { margin: 8px 4px 0; font-size: 14px; }

  .savebar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 20; backdrop-filter: saturate(180%) blur(20px);
    -webkit-backdrop-filter: saturate(180%) blur(20px); background: color-mix(in srgb, var(--bg) 76%, transparent);
    border-top: 1px solid var(--line); padding-bottom: env(safe-area-inset-bottom); }
  .savebar .inner { max-width: 760px; margin: 0 auto; padding: 12px 24px; display: flex; align-items: center; gap: 14px; }
  .savebar .state { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 10px; font-size: 14px; color: var(--muted); }
  .sdot { flex: none; width: 9px; height: 9px; border-radius: 50%; background: var(--green); transition: background 0.3s ease; }
  .savebar.dirty .sdot { background: var(--orange); }
  .savebar.failed .sdot { background: var(--red); }
  .savebar.failed #saveState { color: var(--red); }
  .savebar.done #saveState { color: var(--text); }
  .savebar .spinner { display: none; }
  .savebar.busy .spinner { display: block; color: var(--blue); }
  .savebar.busy .sdot { display: none; }
  .savebar.busy #saveState { color: var(--text); }
  .savebar #saveBtn { flex: none; min-width: 96px; }
  .spinner { flex: none; width: 16px; height: 16px; border-radius: 50%; border: 2px solid color-mix(in srgb, currentColor 22%, transparent);
    border-top-color: currentColor; animation: spin 0.8s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .backdrop { position: fixed; inset: 0; z-index: 50; display: flex; align-items: center; justify-content: center; padding: 16px;
    background: rgba(0, 0, 0, 0.36); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); animation: fade 0.2s ease; }
  .backdrop.top { z-index: 60; }
  .sheet { background: var(--card-solid); color: var(--text); border: 1px solid var(--line); border-radius: 22px;
    box-shadow: 0 30px 90px rgba(0, 0, 0, 0.32); animation: rise 0.28s cubic-bezier(.2, .8, .2, 1); }
  @keyframes fade { from { opacity: 0; } }
  @keyframes rise { from { opacity: 0; transform: translateY(18px) scale(0.985); } }
  .sheet.small { width: min(380px, 100%); padding: 22px 22px 18px; }
  .sheet.small h3 { margin: 0 0 6px; font-size: 17px; font-weight: 600; }
  .sheet.small p { margin: 0 0 14px; color: var(--muted); font-size: 13px; }
  .sheet.small p.bad { color: var(--red); }
  .field { width: 100%; font: inherit; font-size: 16px; padding: 10px 14px; border-radius: 12px; border: 1px solid var(--line);
    background: var(--fill); color: var(--text); outline: none; }
  .field:focus { border-color: var(--blue); box-shadow: 0 0 0 3px color-mix(in srgb, var(--blue) 25%, transparent); }
  .buttons { display: flex; justify-content: flex-end; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
  .row .buttons { margin-top: 2px; }
  .sheet.large { width: min(940px, 100%); max-height: 100%; display: flex; flex-direction: column; overflow: hidden; }
  .sheet-head { padding: 16px 22px; border-bottom: 1px solid var(--line); }
  .sheet-head h3 { margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.01em; }
  .sheet-body { flex: 1 1 auto; overflow: auto; overscroll-behavior: contain; padding: 18px 22px 24px; }
  .sheet-foot { display: flex; align-items: center; gap: 10px; padding: 12px 22px; border-top: 1px solid var(--line);
    background: color-mix(in srgb, var(--text) 2%, transparent); }
  .sheet-foot .spacer { flex: 1; }
  .sheet .group { background: color-mix(in srgb, var(--text) 3.5%, transparent); box-shadow: none; backdrop-filter: none; -webkit-backdrop-filter: none; }
  .sheet h4 { margin: 24px 4px 10px; font-size: 15px; font-weight: 700; }
  .hints { margin: 10px 18px 0; color: var(--muted); font-size: 13px; }
  .hints p { margin: 5px 0; }
  code { font-family: var(--mono); font-size: 12.5px; color: var(--text); background: var(--fill); padding: 1px 6px; border-radius: 6px;
    word-break: break-all; user-select: all; -webkit-user-select: all; }
  .lookbar { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-top: 18px; }
  .looking { display: inline-flex; align-items: center; gap: 8px; color: var(--muted); font-size: 13px; }
  .looking .spinner { color: var(--blue); }
  .result { margin-top: 12px; }
  .result .big { font-size: 17px; font-weight: 600; letter-spacing: -0.01em; }
  .result.fail .big { color: var(--red); }
  .result p { margin: 4px 0 0; color: var(--muted); font-size: 13px; }
  .result pre { margin: 8px 0 0; padding: 10px 12px; border-radius: 10px; background: var(--fill); font-family: var(--mono); font-size: 12px;
    white-space: pre-wrap; word-break: break-word; max-height: 180px; overflow: auto; }
  .result .hint { color: var(--text); font-size: 14px; margin-top: 8px; }
  .tools { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }
  .tool-buttons { display: flex; flex-wrap: wrap; gap: 8px; }
  .stage-box { margin-top: 12px; }
  .stage { position: relative; margin: 0 auto; border-radius: 14px; overflow: hidden; background: #0b0b0d; touch-action: none;
    user-select: none; -webkit-user-select: none; cursor: crosshair; box-shadow: 0 0 0 1px var(--line); }
  .stage img { position: absolute; inset: 0; width: 100%; height: 100%; display: block; pointer-events: none; }
  .stage svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  .stage .sky { fill: none; stroke: #0a84ff; stroke-width: 2; vector-effect: non-scaling-stroke; }
  .stage .ignore { fill: rgba(255, 69, 58, 0.14); stroke: #ff453a; stroke-width: 1.5; stroke-dasharray: 5 4; vector-effect: non-scaling-stroke; }
  .stage .src { fill: none; stroke-width: 1.3; vector-effect: non-scaling-stroke; }
  .stage .src.in { stroke: #30d158; }
  .stage .src.out { stroke: rgba(255, 255, 255, 0.3); }
  .xs { position: absolute; inset: 0; pointer-events: none; }
  .x { pointer-events: auto; position: absolute; width: 24px; height: 24px; padding: 0; border-radius: 50%; display: grid; place-items: center;
    background: #ff453a; color: #fff; font-size: 15px; line-height: 1; border: 2px solid #fff; box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35); }
  .stage-empty { display: grid; place-items: center; text-align: center; min-height: 180px; padding: 32px 24px; border-radius: 14px;
    border: 1.5px dashed color-mix(in srgb, var(--text) 16%, transparent); color: var(--muted); font-size: 14px; }
  .count { margin: 10px 2px 0; font-size: 14px; font-weight: 600; min-height: 1.4em; }
  .count:empty { margin: 0; min-height: 0; }

  @media (max-width: 640px) {
    .bar { padding: 10px 16px; }
    main { padding: 10px 16px 132px; }
    h1.large { font-size: 30px; }
    .row.wrap { flex-wrap: wrap; }
    .row.wrap > .control { flex-basis: 100%; justify-content: flex-start; }
    .seg span { padding: 6px 10px; }
    .cam::before { left: 18px; }
    .thumb { width: 72px; height: 41px; }
    .savebar .inner { padding: 10px 16px; }
    .steps li + li::before { width: 10px; }
    .backdrop.full { padding: 0; align-items: stretch; }
    .backdrop.full .sheet.large { width: 100%; max-height: none; border: 0; border-radius: 0; }
    .sheet-body { padding: 16px 16px 22px; }
    .sheet-foot { padding: 10px 16px; }
  }
  @media (max-width: 360px) {
    .seg span { padding: 6px 6px; }
  }
</style>
</head>
<body>
<header><div class="bar">
  <a class="back" id="back" href="/"><svg viewBox="0 0 11 19" aria-hidden="true"><path d="M9.5 1.5 2 9.5l7.5 8" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg><span data-t="back"></span></a>
  <span class="bar-title" id="barTitle" data-t="title" aria-hidden="true"></span>
  <span class="version" id="version"></span>
</div></header>
<main>
  <h1 class="large" id="largeTitle" data-t="title"></h1>
  <div class="card notice" id="loading" role="status"><span class="spinner"></span><span data-t="loading"></span></div>
  <div class="card notice error" id="loadError" hidden><b data-t="loadFailed"></b><code id="loadErrorText"></code><button class="small" id="loadRetry" data-t="loadRetry"></button></div>
  <div class="banner" id="pendingBanner" role="status" hidden><span class="pdot"></span><span data-t="pending"></span></div>

  <section class="card welcome" id="welcome" aria-labelledby="welcomeTitle" hidden>
    <h2 id="welcomeTitle" data-t="welcomeTitle"></h2>
    <p data-t="welcomeText"></p>
    <ol class="steps">
      <li><button type="button" class="step" id="step1"><span class="tick">1</span><span data-t="step1"></span></button></li>
      <li><button type="button" class="step" id="step2"><span class="tick">2</span><span data-t="step2"></span></button></li>
      <li><button type="button" class="step" id="step3"><span class="tick">3</span><span data-t="step3"></span></button></li>
    </ol>
    <p class="then" data-t="welcomeSave"></p>
  </section>

  <div id="form" hidden>
    <section class="sec" id="secSite" aria-labelledby="siteTitle">
      <h2 id="siteTitle"><span class="icon site"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/></svg></span><span data-t="siteTitle"></span></h2>
      <div class="group">
        <label class="row"><span class="label" data-t="siteName"></span><span class="control"><input class="text" id="siteName" maxlength="60" autocomplete="off" data-ph="siteNamePh"></span></label>
        <label class="row"><span class="label" data-t="latitude"></span><span class="control"><input class="text" id="lat" autocomplete="off" spellcheck="false" data-ph="latPh"><span class="after" id="latValue"></span></span></label>
        <label class="row"><span class="label" data-t="longitude"></span><span class="control"><input class="text" id="lon" autocomplete="off" spellcheck="false" data-ph="lonPh"><span class="after" id="lonValue"></span></span></label>
      </div>
      <p class="foot"><span class="warn" id="siteWarn" data-t="bothOrNeither" hidden></span><span data-t="siteHint"></span></p>
    </section>

    <section class="sec" id="secCameras" aria-labelledby="camerasTitle">
      <h2 id="camerasTitle"><span class="icon cams"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 8.5A1.5 1.5 0 0 1 5 7h2.5l1.6-2h5.8l1.6 2H19a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z"/><circle cx="12" cy="12.8" r="3.4"/></svg></span><span data-t="camerasTitle"></span></h2>
      <div class="group" id="cameraList"></div>
      <p class="foot" data-t="camerasFoot"></p>
    </section>

    <section class="sec" id="secDecision" aria-labelledby="decisionTitle">
      <h2 id="decisionTitle"><span class="icon decide"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7.5 18.5h9.5a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7 9.9a4.3 4.3 0 0 0 .5 8.6z"/></svg></span><span data-t="decisionTitle"></span></h2>
      <div class="group">
        <div class="row wrap"><span class="label" id="toleranceLabel" data-t="tolerance"></span><span class="control">
          <span class="seg" role="radiogroup" aria-labelledby="toleranceLabel">
            <label><input type="radio" name="tolerance" value="lenient"><span data-t="lenient"></span></label>
            <label><input type="radio" name="tolerance" value="standard"><span data-t="standard"></span></label>
            <label><input type="radio" name="tolerance" value="strict"><span data-t="strict"></span></label>
          </span></span></div>
        <div class="row explain" id="toleranceLine" aria-live="polite"></div>
      </div>
      <p class="foot" data-t="toleranceNote"></p>
    </section>

    <section class="sec" id="secReminders" aria-labelledby="remindersTitle">
      <h2 id="remindersTitle"><span class="icon remind"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 16.5v-5a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 20.5a2.2 2.2 0 0 0 4 0"/></svg></span><span data-t="remindersTitle"></span></h2>
      <div class="group">
        <label class="row"><span class="label grow" data-t="onClear"></span><input type="checkbox" class="switch" role="switch" id="onClear"></label>
        <label class="row"><span class="label grow" data-t="onClearLost"></span><input type="checkbox" class="switch" role="switch" id="onClearLost"></label>
        <div class="row" id="repeatRow"><span class="label grow"><span data-t="repeatBefore"></span><input class="num" id="repeat" type="number" min="0" max="1440" step="1" inputmode="decimal" data-label="repeatAria"><span data-t="repeatAfter"></span><small class="sub" id="repeatNote"></small></span></div>
        <label class="row"><span class="label grow" data-t="onCameraLost"></span><input type="checkbox" class="switch" role="switch" id="onCameraLost"></label>
      </div>

      <h3 class="sub" data-t="pushTitle"></h3>
      <div class="group" id="pushGroup">
        <div class="row"><span class="label grow" id="pushState"></span>
          <span class="control"><button type="button" class="small plain" id="pushOff" data-t="pushTurnOff"></button><button type="button" class="small tinted" id="pushOpen"></button></span></div>
        <div class="row column" id="pushForm" hidden>
          <span class="seg" role="radiogroup" data-label="pushService">
            <label><input type="radio" name="pushService" value="wxpusher"><span data-t="wxpusher"></span></label>
            <label><input type="radio" name="pushService" value="serverchan"><span data-t="serverchan"></span></label>
          </span>
          <p class="note" id="pushSteps" style="margin:0"></p>
          <input class="field mono" id="pushToken" autocomplete="off" spellcheck="false" maxlength="200" data-label="pushToken">
          <div class="buttons"><button type="button" class="small plain" id="pushCancel" data-t="cancel"></button><button type="button" class="small" id="pushSave" data-t="pushSaveTest"></button></div>
        </div>
      </div>
      <p class="foot"><span id="pushResult" aria-live="polite"></span> <span data-t="pushNow"></span></p>

      <h3 class="sub" id="mailBlock" data-t="mailTitle"></h3>
      <div class="group" id="mailGroup">
        <label class="row"><span class="label grow" data-t="mailOn"></span><input type="checkbox" class="switch" role="switch" id="mailOn"></label>
        <div id="mailFields">
          <div class="row wrap"><span class="label" id="providerLabel" data-t="provider"></span><span class="control">
            <span class="seg" role="radiogroup" aria-labelledby="providerLabel">
              <label><input type="radio" name="provider" value="qq"><span>QQ</span></label>
              <label><input type="radio" name="provider" value="163"><span>163</span></label>
              <label><input type="radio" name="provider" value="126"><span>126</span></label>
              <label><input type="radio" name="provider" value="gmail"><span>Gmail</span></label>
              <label><input type="radio" name="provider" value="other"><span data-t="providerOther"></span></label>
            </span></span></div>
          <div id="mailServer">
            <label class="row"><span class="label" data-t="host"></span><span class="control"><input class="text mono" id="mailHost" autocomplete="off" spellcheck="false" placeholder="smtp.example.com"></span></label>
            <label class="row"><span class="label" data-t="port"></span><span class="control"><input class="text" id="mailPort" type="number" min="1" max="65535" inputmode="numeric"></span></label>
            <div class="row wrap"><span class="label" id="securityLabel" data-t="security"></span><span class="control">
              <span class="seg" role="radiogroup" aria-labelledby="securityLabel">
                <label><input type="radio" name="security" value="ssl"><span>SSL</span></label>
                <label><input type="radio" name="security" value="starttls"><span>STARTTLS</span></label>
                <label><input type="radio" name="security" value="none"><span data-t="secNone"></span></label>
              </span></span></div>
          </div>
          <label class="row"><span class="label" data-t="mailUser"></span><span class="control"><input class="text" id="mailUser" type="email" autocomplete="off" spellcheck="false" data-ph="mailUserPh"></span></label>
          <label class="row"><span class="label" data-t="mailPass"></span><span class="control"><input class="text" id="mailPass" type="password" autocomplete="new-password"></span></label>
          <label class="row"><span class="label" data-t="mailTo"></span><span class="control"><input class="text" id="mailTo" autocomplete="off" spellcheck="false"></span></label>
        </div>
      </div>
      <p class="foot" id="mailFoot"><span class="warn" id="mailWarn" data-t="mailNeeds" hidden></span><span id="mailHint" data-t="mailHint"></span></p>

      <div class="testline"><button type="button" class="tinted" id="testBtn" data-t="testReminder"></button><span class="note" id="testNote"></span></div>
      <div class="results" id="testResult" aria-live="polite"></div>
    </section>

    <section class="sec" id="secShare" aria-labelledby="shareTitle">
      <h2 id="shareTitle"><span class="icon share"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 9.5a13.5 13.5 0 0 1 19 0"/><path d="M5.8 13a8.8 8.8 0 0 1 12.4 0"/><path d="M9.1 16.4a4.2 4.2 0 0 1 5.8 0"/><circle cx="12" cy="19.6" r="0.9" fill="currentColor"/></svg></span><span data-t="shareTitle"></span></h2>
      <div class="group">
        <label class="row"><span class="label grow" data-t="shareLan"></span><input type="checkbox" class="switch" role="switch" id="shareLan"></label>
        <div class="row"><span class="label grow"><span data-t="code"></span><small class="sub" id="codeState"></small></span>
          <span class="control"><button type="button" class="small plain" id="codeClear" data-t="codeClear"></button><button type="button" class="small tinted" id="codeOpen"></button></span></div>
      </div>
      <p class="foot"><span id="codeResult" aria-live="polite"></span> <span data-t="shareNote"></span> <span data-t="codeNote"></span></p>
    </section>
  </div>
</main>

<div class="savebar" id="saveBar" hidden>
  <div class="inner">
    <span class="state"><span class="sdot"></span><span class="spinner"></span><span id="saveState" aria-live="polite"></span></span>
    <button type="button" id="saveBtn" data-t="save"></button>
  </div>
</div>

<div class="backdrop full" id="editor" hidden>
  <div class="sheet large" role="dialog" aria-modal="true" aria-labelledby="edTitle">
    <div class="sheet-head"><h3 id="edTitle"></h3></div>
    <div class="sheet-body">
      <div class="group">
        <label class="row"><span class="label" data-t="name"></span><span class="control"><input class="text mono" id="edName" maxlength="40" autocomplete="off" spellcheck="false"></span></label>
        <div class="row wrap"><span class="label" id="edTypeLabel" data-t="type"></span><span class="control">
          <span class="seg" role="radiogroup" aria-labelledby="edTypeLabel">
            <label><input type="radio" name="edType" value="stream"><span data-t="typeStream"></span></label>
            <label><input type="radio" name="edType" value="snapshot"><span data-t="typeSnapshot"></span></label>
            <label><input type="radio" name="edType" value="file"><span data-t="typeFile"></span></label>
          </span></span></div>
        <label class="row stack"><span class="label" id="edAddressLabel"></span><input class="text mono" id="edAddress" autocomplete="off" spellcheck="false"></label>
      </div>
      <p class="foot" id="edNameNote"></p>
      <p class="foot warn" id="edAddressNote" hidden></p>
      <div class="hints" id="edHints"></div>

      <div class="lookbar">
        <button type="button" id="edLook"></button>
        <span class="looking" id="edLooking" hidden><span class="spinner"></span><span data-t="looking"></span><span id="edElapsed"></span></span>
      </div>
      <div class="result" id="edFound" aria-live="polite" hidden>
        <div class="big" id="edFoundText"></div>
        <p id="edFoundFacts"></p>
        <p data-t="foundGuide"></p>
      </div>
      <div class="result fail" id="edFail" aria-live="polite" hidden>
        <div class="big" data-t="lookFailed"></div>
        <pre id="edFailText"></pre>
        <p class="hint" id="edFailHint"></p>
      </div>

      <h4 data-t="outline"></h4>
      <div class="tools">
        <span class="seg" role="radiogroup" data-label="toolsLabel">
          <label><input type="radio" name="edTool" value="rect"><span data-t="toolRect"></span></label>
          <label><input type="radio" name="edTool" value="circle"><span data-t="toolCircle"></span></label>
          <label><input type="radio" name="edTool" value="ignore"><span data-t="toolIgnore"></span></label>
        </span>
        <span class="tool-buttons"><button type="button" class="small plain" id="edWhole" data-t="wholePicture"></button><button type="button" class="small plain" id="edClearIgnore" data-t="clearIgnore"></button></span>
      </div>
      <p class="note" id="edToolHint"></p>
      <div class="stage-box">
        <div class="stage" id="stage" hidden><img id="stageImg" alt="" draggable="false"><svg id="stageSvg" aria-hidden="true"></svg><div class="xs" id="stageXs"></div></div>
        <div class="stage-empty" id="stageEmpty"></div>
      </div>
      <p class="count" id="edCount" aria-live="polite"></p>
      <p class="note" id="edPictureNote"></p>
      <p class="note" id="edOther" hidden></p>
    </div>
    <div class="sheet-foot">
      <button type="button" class="danger" id="edRemove" data-t="remove"></button>
      <span class="spacer"></span>
      <button type="button" class="plain" id="edCancel" data-t="cancel"></button>
      <button type="button" id="edDone" data-t="done"></button>
    </div>
  </div>
</div>

<div class="backdrop top" id="dialog" hidden>
  <div class="sheet small" role="dialog" aria-modal="true" aria-labelledby="dialogTitle">
    <h3 id="dialogTitle"></h3>
    <p id="dialogNote"></p>
    <input class="field" id="dialogInput" autocomplete="off" spellcheck="false" hidden>
    <div class="buttons"><button type="button" class="plain" id="dialogCancel" data-t="cancel"></button><button type="button" id="dialogOk"></button></div>
  </div>
</div>

<script>
"use strict";
const T = __TEXTS__;
const VERSION = __VERSION__;
// Per tolerance: the % of the sky with stars that opens the roof, and the % of a clear night's stars below which thin cloud keeps it closed.
const TOLERANCE = __TOLERANCE__;
const LANG = document.documentElement.lang;
const PROVIDERS = {qq: ["smtp.qq.com", 465, "ssl"], "163": ["smtp.163.com", 465, "ssl"], "126": ["smtp.126.com", 465, "ssl"], gmail: ["smtp.gmail.com", 465, "ssl"]};
const PLACEHOLDERS = {
  stream: "rtsp://user:password@192.168.1.64:554/Streaming/Channels/101",
  snapshot: "http://192.168.1.70/current/tmp/image.jpg",
  file: "C:/allsky/latest.jpg",
};
const FORMATS = [["hikvision", "rtsp://user:password@IP:554/Streaming/Channels/101"], ["dahua", "rtsp://user:password@IP:554/cam/realmonitor?channel=1&subtype=0"]];
const SERVICES = {wxpusher: "WxPusher", serverchan: "Server酱"};
const WXPUSHER = "https://wxpusher.zjiecode.com/docs/";
const NAME = /^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$/;
const CODE = /^[A-Za-z0-9]{4,32}$/;
const VARIABLE = /^\$\{[A-Za-z_][A-Za-z0-9_]*\}$/;
const STAMP = Date.now();

const byId = (id) => document.getElementById(id);
const known = (value) => value !== null && value !== undefined;
const r3 = (value) => Math.round(value * 1000) / 1000;
const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
const fmt = (text, values) => text.replace(/\{(\w+)\}/g, (match, key) => (key in values ? String(values[key]) : match));
const setText = (id, text) => { byId(id).textContent = text; };
const radios = (name) => [...document.querySelectorAll(`input[name="${name}"]`)];
const checkRadio = (name, value) => radios(name).forEach((input) => { input.checked = input.value === value; });
const radioValue = (name) => { const input = radios(name).find((each) => each.checked); return input ? input.value : null; };
function make(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (known(text)) node.textContent = text;
  return node;
}
const CAMERA_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 8.5A1.5 1.5 0 0 1 5 7h2.5l1.6-2h5.8l1.6 2H19a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z"/><circle cx="12" cy="12.8" r="3.4"/></svg>';

for (const node of document.querySelectorAll("[data-t]")) node.textContent = T[node.dataset.t];
for (const node of document.querySelectorAll("[data-ph]")) node.placeholder = T[node.dataset.ph];
for (const node of document.querySelectorAll("[data-label]")) node.setAttribute("aria-label", T[node.dataset.label]);
setText("version", fmt(T.version, {v: VERSION}));

async function post(path, payload, timeout, controller) {
  controller = controller || new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout || 30000);
  try {
    const response = await fetch(path, {method: "POST", cache: "no-store", signal: controller.signal,
      headers: {"Content-Type": "application/json", "X-Sky-Monitor": "1"}, body: JSON.stringify(payload || {})});
    let body = {};
    try { body = await response.json(); } catch (error) { /* no JSON */ }
    return {ok: response.ok, status: response.status, body: body || {}};
  } finally {
    clearTimeout(timer);
  }
}

// ---- Coordinates: the server's parser, mirrored for display only (the server decides) ----
const HEMISPHERES = [["北纬", "N"], ["南纬", "S"], ["东经", "E"], ["西经", "W"]];
function parseAngle(text, kind) {
  let raw = String(text || "").normalize("NFKC").replace(/\u2212/g, "-").trim().toUpperCase();
  if (!raw) return null;
  for (const [word, letter] of HEMISPHERES) raw = raw.split(word).join(" " + letter + " ");
  const letters = new Set(raw.match(/[A-Z]/g) || []);
  const allowed = kind === "latitude" ? "NS" : "EW";
  if (letters.size > 1 || [...letters].some((letter) => !allowed.includes(letter))) return NaN;
  const numbers = raw.match(/\d+(?:\.\d+)?/g) || [];
  if (numbers.length < 1 || numbers.length > 3) return NaN;
  const parts = numbers.map(Number);
  if (parts.slice(1).some((part) => part >= 60) || (parts.length > 1 && !Number.isInteger(parts[0]))) return NaN;
  let value = parts.reduce((sum, part, power) => sum + part / 60 ** power, 0);
  const negative = raw.trimStart().startsWith("-");
  if (negative && letters.size) return NaN;
  if (negative || letters.has("S") || letters.has("W")) value = -value;
  const limit = kind === "latitude" ? 90 : 180;
  if (value < -limit || value > limit) return NaN;
  return Math.round(value * 1e6) / 1e6;
}
const parsed = (value) => typeof value === "number" && !Number.isNaN(value);

// ---- What the page edits ----
let loaded = null;   // the last answer of /api/settings
let model = null;    // the page's copy, edited in place
let baseline = "";   // the payload as loaded: anything else is unsaved
let phase = "idle";  // idle | saving | restarting
let saveMessage = null;
let keys = 0;
const looks = new Map();          // camera key -> its look through the camera in this session
const cameraErrors = new Map();   // camera key -> the server's complaint

function cameraFrom(entry) {
  return {
    index: entry.index, original: entry, name: entry.name || "", type: entry.type || "stream",
    address: (entry.type === "file" ? entry.path : entry.url) || "",
    rectangle: entry.rectangle ? entry.rectangle.slice() : null, circle: entry.circle ? entry.circle.slice() : null,
    exclude: (entry.exclude || []).map((box) => box.slice()), other: entry.other || [],
  };
}
function providerOf(host, port, security) {
  for (const [key, [h, p, s]] of Object.entries(PROVIDERS)) {
    if (String(host || "").toLowerCase() === h && Number(port) === p && security === s) return key;
  }
  return host ? "other" : "";
}
function modelFrom(data) {
  const mail = data.email;
  return {
    site: {name: data.site.name || "", latitude: known(data.site.latitude) ? String(data.site.latitude) : "",
      longitude: known(data.site.longitude) ? String(data.site.longitude) : ""},
    tolerance: data.decision.cloud_tolerance || "standard",
    cameras: data.cameras.map((entry) => ({...cameraFrom(entry), key: ++keys})),
    reminders: {onClear: !!data.reminders.on_clear, onClearLost: !!data.reminders.on_clear_lost,
      repeat: String(data.reminders.repeat_minutes), onCameraLost: !!data.reminders.on_camera_lost},
    email: {enabled: !!mail.enabled, provider: providerOf(mail.host, mail.port, mail.security), host: mail.host || "",
      port: String(mail.port || 465), security: mail.security || "ssl", username: mail.username || "",
      to: (mail.to || []).join(", "), password: "", passwordSet: !!mail.password_set},
    push: {enabled: !!data.push.enabled, service: data.push.service || "wxpusher"},
    share: data.web.share === "lan" ? "lan" : "local",
    codeSet: !!data.web.code_set,
  };
}
function numberOr(text) {
  const trimmed = String(text).trim();
  return trimmed !== "" && Number.isFinite(Number(trimmed)) ? Number(trimmed) : trimmed;
}
function cameraPayload(camera) {
  const address = camera.address.trim();
  return {
    index: camera.index, name: camera.name.trim(), type: camera.type,
    url: camera.type === "file" ? null : address, path: camera.type === "file" ? address : null,
    rectangle: camera.rectangle, circle: camera.circle, exclude: camera.exclude.length ? camera.exclude : null,
  };
}
function payload() {
  const mail = model.email;
  const username = mail.username.trim();
  // The sender follows the address unless the file names a sender of its own.
  const before = loaded.email;
  const sender = !before.from ? "" : before.from === before.username ? username : before.from;
  const email = {enabled: mail.enabled, host: mail.host.trim(), port: numberOr(mail.port), security: mail.security,
    username, from: sender, to: mail.to.trim() || username};
  if (mail.password) email.password = mail.password;
  return {
    site: {name: model.site.name.trim(), latitude: model.site.latitude.trim(), longitude: model.site.longitude.trim()},
    decision: {cloud_tolerance: model.tolerance},
    cameras: model.cameras.map(cameraPayload),
    reminders: {on_clear: model.reminders.onClear, on_clear_lost: model.reminders.onClearLost,
      repeat_minutes: numberOr(model.reminders.repeat), on_camera_lost: model.reminders.onCameraLost},
    email,
    web: {share: model.share},
  };
}
const snapshot = () => JSON.stringify(payload());
const isDirty = () => model !== null && snapshot() !== baseline;

// ---- Addresses as shown: passwords masked, ${VARIABLES} as they are ----
function masked(address) {
  const keep = (secret) => (VARIABLE.test(secret) ? secret : "•••");
  return String(address)
    .replace(/^([A-Za-z][A-Za-z0-9+.\-]*:\/\/[^\/@:\s]*):([^\/@\s]*)@/, (match, head, secret) => `${head}:${keep(secret)}@`)
    .replace(/\b(password|passwd|pwd|token|secret|key|auth)=([^&\s]+)/gi, (match, key, secret) => `${key}=${keep(secret)}`);
}
function outlineSummary(camera) {
  const parts = [];
  if (camera.circle) parts.push(T.outlineCircle);
  if (camera.rectangle) parts.push(T.outlineRect);
  if (!camera.circle && !camera.rectangle) parts.push(T.outlineWhole);
  if (camera.exclude.length) parts.push(fmt(T.outlineIgnore, {n: camera.exclude.length}));
  return parts.join(" · ");
}
const KINDS = {stream: "kindStream", snapshot: "kindSnapshot", file: "kindFile"};

// ---- Rendering ----
function renderAll() {
  byId("siteName").value = model.site.name;
  byId("lat").value = model.site.latitude;
  byId("lon").value = model.site.longitude;
  checkRadio("tolerance", model.tolerance);
  byId("onClear").checked = model.reminders.onClear;
  byId("onClearLost").checked = model.reminders.onClearLost;
  byId("repeat").value = model.reminders.repeat;
  byId("onCameraLost").checked = model.reminders.onCameraLost;
  byId("shareLan").checked = model.share === "lan";
  byId("pushForm").hidden = true;
  renderCameras();
  renderPush();
  renderMail();
  renderCode();
  refresh();
}
// What follows every edit.
function refresh() {
  if (!model) return;
  const latitude = showAngle("lat", "latValue", "latitude");
  const longitude = showAngle("lon", "lonValue", "longitude");
  byId("siteWarn").hidden = (latitude === null) === (longitude === null);
  const [open, thin] = TOLERANCE[model.tolerance] || TOLERANCE.standard;
  setText("toleranceLine", fmt(T.toleranceLine, {open, thin}));
  const repeat = Number(model.reminders.repeat);
  const repeatOk = model.reminders.repeat.trim() !== "" && Number.isFinite(repeat) && repeat >= 0 && repeat <= 1440;
  setInvalid(byId("repeat"), !repeatOk);
  setText("repeatNote", repeatOk ? T.repeatNote : T.repeatInvalid);
  byId("repeatNote").className = "sub" + (repeatOk ? "" : " warn");
  byId("repeatRow").classList.toggle("off", !model.reminders.onClear);
  const mail = model.email;
  byId("mailWarn").hidden = !mail.enabled || (!!mail.host.trim() && !!(mail.to.trim() || mail.username.trim()));
  renderWelcome(latitude, longitude);
  renderSaveBar();
  renderTest();
}
function showAngle(inputId, outputId, kind) {
  const value = parseAngle(byId(inputId).value, kind);
  const output = byId(outputId);
  output.className = "after" + (value !== null && !parsed(value) ? " warn" : "");
  output.textContent = value === null ? "" : parsed(value) ? fmt(T.storedAs, {v: value}) : T.notUnderstood;
  return value;
}
function setInvalid(input, invalid) {
  if (invalid) input.setAttribute("aria-invalid", "true");
  else input.removeAttribute("aria-invalid");
}
function renderWelcome(latitude, longitude) {
  const shown = !!loaded && !loaded.cameras.length;
  byId("welcome").hidden = !shown;
  if (!shown) return;
  const mail = model.email;
  const done = [
    parsed(latitude) && parsed(longitude),
    model.cameras.length > 0,
    model.push.enabled || (mail.enabled && !!mail.host.trim() && !!(mail.to.trim() || mail.username.trim())),
  ];
  done.forEach((ok, index) => {
    const step = byId("step" + (index + 1));
    step.classList.toggle("done", ok);
    step.querySelector(".tick").textContent = ok ? "✓" : String(index + 1);
  });
}
function renderSaveBar() {
  const bar = byId("saveBar");
  const dirty = isDirty();
  // A failed save's message stands until the settings change again.
  if (saveMessage && saveMessage.sent && saveMessage.sent !== snapshot()) saveMessage = null;
  bar.hidden = !model;
  bar.className = "savebar" + (dirty ? " dirty" : "") + (saveMessage ? " " + saveMessage.kind : "");
  const button = byId("saveBtn");
  button.disabled = !dirty || phase !== "idle";
  button.textContent = phase === "saving" ? T.saving : T.save;
  setText("saveState", saveMessage ? saveMessage.text : dirty ? T.unsaved : T.clean);
}

function renderCameras() {
  const list = byId("cameraList");
  list.textContent = "";
  model.cameras.forEach((camera, position) => {
    const row = make("div", "row cam");
    row.dataset.position = String(position);
    const thumb = make("div", "thumb");
    thumb.innerHTML = CAMERA_ICON;
    const look = looks.get(camera.key);
    const source = look ? look.image : camera.index !== null ? "/preview/" + encodeURIComponent(camera.original.name) + ".jpg?t=" + STAMP : "";
    if (source) {
      const picture = make("img");
      picture.alt = "";
      picture.onerror = () => picture.remove();
      picture.src = source;
      thumb.append(picture);
    }
    const info = make("div", "info");
    const name = make("div", "name", camera.name);
    const before = camera.index === null ? null : JSON.stringify(cameraPayload(cameraFrom(camera.original)));
    if (camera.index === null) name.append(make("span", "tag new", T.badgeNew));
    else if (JSON.stringify(cameraPayload(camera)) !== before) name.append(make("span", "tag", T.badgeEdited));
    const address = make("div", "addr", T[KINDS[camera.type]] + " · " + masked(camera.address));
    address.title = masked(camera.address);
    info.append(name, address, make("div", "meta", outlineSummary(camera)));
    const problem = cameraErrors.get(camera.key);
    if (problem) {
      row.classList.add("invalid");
      info.append(make("div", "err", problem));
    }
    const editButton = make("button", "small plain", T.edit);
    editButton.type = "button";
    editButton.dataset.key = String(camera.key);
    editButton.setAttribute("aria-label", T.edit + " " + camera.name);
    editButton.onclick = (event) => { event.stopPropagation(); openEditor(camera); };
    row.onclick = () => openEditor(camera);
    row.append(thumb, info, editButton);
    list.append(row);
  });
  if (!model.cameras.length) list.append(make("div", "row empty", T.noCameras));
  const addRow = make("div", "row add-row");
  const add = make("button", "add");
  add.type = "button";
  add.id = "addCamera";
  add.append(make("span", "plus", "+"), T.addCamera);
  add.onclick = () => openEditor(null);
  addRow.append(add);
  list.append(addRow);
}

function renderPush() {
  const push = model.push;
  setText("pushState", push.enabled ? fmt(T.pushOn, {service: SERVICES[push.service] || push.service}) : T.pushOff);
  setText("pushOpen", push.enabled ? T.pushChange : T.pushSetUp);
  const editing = !byId("pushForm").hidden;
  byId("pushOpen").hidden = editing;
  byId("pushOff").hidden = editing || !push.enabled;
}
function closePushForm() {
  byId("pushForm").hidden = true;
  byId("pushResult").className = "";
  setText("pushResult", "");
  renderPush();
  byId("pushOpen").focus();
}
function renderPushSteps() {
  const service = radioValue("pushService") || "wxpusher";
  const steps = byId("pushSteps");
  steps.textContent = "";
  if (service === "wxpusher") {
    const [before, after] = T.wxSteps.split("{link}");
    const link = make("a", "", "wxpusher.zjiecode.com/docs");
    link.href = WXPUSHER;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    steps.append(before, link, after);
  } else {
    steps.append(T.scSteps);
  }
  byId("pushToken").placeholder = service === "wxpusher" ? T.tokenPh : T.sendKeyPh;
}
function renderMail() {
  const mail = model.email;
  byId("mailOn").checked = mail.enabled;
  byId("mailFields").hidden = !mail.enabled;
  checkRadio("provider", mail.provider);
  byId("mailServer").hidden = mail.provider !== "other";
  byId("mailHost").value = mail.host;
  byId("mailPort").value = mail.port;
  checkRadio("security", mail.security);
  byId("mailUser").value = mail.username;
  byId("mailPass").value = mail.password;
  byId("mailPass").placeholder = mail.passwordSet ? T.mailPassStored : T.mailPassPh;
  byId("mailTo").value = mail.to;
  byId("mailTo").placeholder = mail.username.trim() || T.mailToPh;
}
function renderCode() {
  setText("codeState", model.codeSet ? T.codeSet : T.codeUnset);
  setText("codeOpen", model.codeSet ? T.codeChange : T.codeSetUp);
  byId("codeClear").hidden = !model.codeSet;
}
let testing = false;
function renderTest() {
  const dirty = isDirty();
  byId("testBtn").disabled = dirty || testing || phase !== "idle";
  setText("testNote", dirty ? T.testUnsaved : loaded && loaded.pending ? T.testPending : "");
}
function line(text, kind) {
  const paragraph = make("p", kind || "", text);
  return paragraph;
}

// ---- Loading and saving ----
async function load(keepMessage) {
  let data;
  try {
    const response = await fetch("/api/settings", {cache: "no-store"});
    data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "HTTP " + response.status);
  } catch (error) {
    byId("loading").hidden = true;
    byId("loadError").hidden = false;
    setText("loadErrorText", String(error.message || error));
    return;
  }
  // Looks through the cameras survive a reload, by camera name.
  const kept = new Map();
  if (model) for (const camera of model.cameras) if (looks.has(camera.key)) kept.set(camera.name, looks.get(camera.key));
  loaded = data;
  model = modelFrom(data);
  looks.clear();
  cameraErrors.clear();
  for (const camera of model.cameras) if (kept.has(camera.name)) looks.set(camera.key, kept.get(camera.name));
  baseline = snapshot();
  if (!keepMessage) saveMessage = null;
  byId("loading").hidden = true;
  byId("loadError").hidden = true;
  byId("form").hidden = false;
  byId("form").inert = false;
  renderPending(!!data.pending);
  renderAll();
}
let pendingTimer = 0;
function renderPending(pending) {
  byId("pendingBanner").hidden = !pending;
  if (pending && !pendingTimer) pendingTimer = setInterval(checkPending, 10000);
  if (!pending && pendingTimer) { clearInterval(pendingTimer); pendingTimer = 0; }
}
async function checkPending() {
  if (phase !== "idle" || !loaded) return;
  try {
    const status = await (await fetch("/api/status", {cache: "no-store"})).json();
    if (!status.settingsPending) {
      loaded.pending = false;
      renderPending(false);
      renderTest();
    }
  } catch (error) { /* starting over: ask again later */ }
}

async function save() {
  if (phase !== "idle" || !isDirty()) return;
  phase = "saving";
  saveMessage = null;
  cameraErrors.clear();
  for (const input of document.querySelectorAll('#form [aria-invalid="true"]')) if (input.id !== "repeat") setInvalid(input, false);
  renderCameras();
  renderSaveBar();
  const sent = snapshot();
  let answer;
  try {
    answer = await post("/api/settings", payload(), 30000);
  } catch (error) {
    phase = "idle";
    saveMessage = {kind: "failed", text: T.saveOffline + (error.message || error), sent};
    refresh();
    return;
  }
  if (!answer.ok || !answer.body.ok) {
    phase = "idle";
    showSaveError(String(answer.body.error || "HTTP " + answer.status));
    saveMessage.sent = sent;
    refresh();
    return;
  }
  if (model.email.password) {
    model.email.password = "";
    model.email.passwordSet = true;
    byId("mailPass").value = "";
    byId("mailPass").placeholder = T.mailPassStored;
  }
  baseline = snapshot();
  if (answer.body.applied === "now") {
    phase = "restarting";
    byId("form").inert = true;
    saveMessage = {kind: "busy", text: T.savedNow};
    refresh();
    waitForReturn();
    return;
  }
  phase = "idle";
  saveMessage = {kind: "done", text: answer.body.applied === "deferred" ? T.savedDeferred : T.savedRestart};
  await load(true);
}
// The monitor starts over in this process: wait for its server to answer with the new settings.
async function waitForReturn() {
  const deadline = Date.now() + 60000;
  let answered = false;
  while (Date.now() < deadline) {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 2500);
    try {
      const response = await fetch("/api/status", {cache: "no-store", signal: controller.signal});
      const status = await response.json();
      answered = true;
      if (!status.settingsPending) {
        location.href = "/";
        return;
      }
    } catch (error) {
      answered = false;
    } finally {
      clearTimeout(timer);
    }
  }
  phase = "idle";
  saveMessage = answered ? {kind: "done", text: T.savedDeferred} : {kind: "failed", text: T.noReturn};
  if (answered) await load(true);
  else refresh();
}
function targetOf(where) {
  const camera = /^camera\[(\d+)\]/.exec(where);
  if (camera) {
    const position = Number(camera[1]);
    const entry = model.cameras[position];
    return {section: "secCameras", camera: entry, label: fmt(T.cameraLabel, {name: entry ? entry.name : position + 1})};
  }
  if (/^cameras?$/.test(where)) return {section: "secCameras", label: T.camerasTitle};
  const site = {"site.latitude": ["lat", T.latitude], "site.longitude": ["lon", T.longitude], "site.name": ["siteName", T.siteName]}[where];
  if (site) return {section: "secSite", field: site[0], label: site[1]};
  if (where.startsWith("site")) return {section: "secSite", label: T.siteTitle};
  if (where.startsWith("decision")) return {section: "secDecision", label: T.decisionTitle};
  if (where.startsWith("reminders")) return {section: "secReminders", field: where.endsWith("repeat_minutes") ? "repeat" : null, label: T.remindersTitle};
  if (where.startsWith("email")) {
    const field = {"email.host": "mailHost", "email.port": "mailPort", "email.username": "mailUser", "email.to": "mailTo", "email.password": "mailPass"}[where];
    return {section: "mailBlock", field, label: T.mailTitle};
  }
  if (where.startsWith("web")) return {section: "secShare", label: T.shareTitle};
  return null;
}
// The server says "<where>: <what>"; show it by the bar and take the operator to the place it names.
function showSaveError(message) {
  const cut = message.indexOf(": ");
  const where = cut > 0 ? message.slice(0, cut) : "";
  const what = cut > 0 ? message.slice(cut + 2) : message;
  const target = targetOf(where);
  saveMessage = {kind: "failed", text: T.saveFailed + (target ? target.label + " — " + what : message)};
  if (!target) return;
  if (target.camera) {
    cameraErrors.set(target.camera.key, what);
    renderCameras();
  }
  const field = target.field && byId(target.field);
  if (field && field.offsetParent !== null) {
    setInvalid(field, true);
    field.focus({preventScroll: true});
  }
  const place = target.camera ? byId("cameraList").querySelector(`[data-position="${model.cameras.indexOf(target.camera)}"]`) : byId(target.section);
  (place || byId(target.section)).scrollIntoView({behavior: "smooth", block: target.camera ? "center" : "start"});
}

// ---- Sheets: the camera editor and small dialogs ----
const sheets = [];
function openSheet(root, cancel) {
  sheets.push({root, cancel, focus: document.activeElement});
  root.hidden = false;
  document.body.classList.add("locked");
}
function closeSheet(root) {
  const at = sheets.findIndex((sheet) => sheet.root === root);
  if (at < 0) return;
  const [sheet] = sheets.splice(at, 1);
  root.hidden = true;
  if (!sheets.length) document.body.classList.remove("locked");
  if (sheet.focus && document.contains(sheet.focus) && sheet.focus.focus) sheet.focus.focus({preventScroll: true});
}
function keepFocusIn(root, event) {
  const items = [...root.querySelectorAll("a[href], button, input")].filter((node) => !node.disabled && node.getClientRects().length
    && !(node.type === "radio" && !node.checked && radios(node.name).some((other) => other.checked)));
  if (!items.length) return;
  const first = items[0], last = items[items.length - 1];
  if (!root.contains(document.activeElement)) { event.preventDefault(); first.focus(); }
  else if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
  else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
}
function dialog({title, note, input, ok, danger, validate}) {
  return new Promise((resolve) => {
    const root = byId("dialog"), field = byId("dialogInput"), noteNode = byId("dialogNote"), okButton = byId("dialogOk");
    setText("dialogTitle", title);
    noteNode.textContent = note || "";
    noteNode.className = "";
    field.hidden = !input;
    if (input) {
      field.type = input.type || "text";
      field.maxLength = input.maxLength || 200;
      field.value = "";
      setInvalid(field, false);
    }
    okButton.textContent = ok || T.ok;
    okButton.className = danger ? "danger" : "";
    const finish = (value) => {
      okButton.onclick = byId("dialogCancel").onclick = field.onkeydown = root.onpointerdown = null;
      closeSheet(root);
      resolve(value);
    };
    const accept = () => {
      const value = input ? field.value.trim() : true;
      const problem = validate ? validate(value) : "";
      if (problem) {
        noteNode.textContent = problem;
        noteNode.className = "bad";
        setInvalid(field, true);
        field.focus();
        return;
      }
      finish(value);
    };
    okButton.onclick = accept;
    byId("dialogCancel").onclick = () => finish(null);
    field.onkeydown = (event) => { if (event.key === "Enter") { event.preventDefault(); accept(); } };
    root.onpointerdown = (event) => { if (event.target === root) finish(null); };
    openSheet(root, () => finish(null));
    (input ? field : danger ? byId("dialogCancel") : okButton).focus();
  });
}

// ---- The camera editor ----
let edit = null;
let drag = null;
let frame = 0;
function defaultName() {
  const names = new Set(model.cameras.map((camera) => camera.name));
  if (!names.has("sky")) return "sky";
  for (let number = 2; ; number++) if (!names.has("camera" + number)) return "camera" + number;
}
function openEditor(camera) {
  if (phase !== "idle" || edit) return;
  const draft = camera
    ? {...camera, rectangle: camera.rectangle && camera.rectangle.slice(), circle: camera.circle && camera.circle.slice(), exclude: camera.exclude.map((box) => box.slice())}
    : {key: ++keys, index: null, original: null, name: defaultName(), type: "stream", address: "", rectangle: null, circle: null, exclude: [], other: []};
  edit = {camera, draft, look: looks.get(draft.key) || null, picture: null, probe: null, timer: 0};
  setText("edTitle", camera ? T.editorEdit : T.editorAdd);
  byId("edName").value = draft.name;
  byId("edAddress").value = draft.address;
  setInvalid(byId("edName"), false);
  showAddressProblem("");
  checkRadio("edType", draft.type);
  checkRadio("edTool", draft.circle && !draft.rectangle ? "circle" : "rect");
  byId("edRemove").hidden = !camera;
  byId("edOther").hidden = !draft.other.length;
  setText("edOther", fmt(T.otherNote, {keys: draft.other.join(", ")}));
  byId("edLook").disabled = false;
  byId("edLooking").hidden = true;
  renderEditorType();
  renderNameNote();
  renderToolHint();
  showResult(edit.look, null);
  showPicture();
  openSheet(byId("editor"), closeEditor);
  byId("editor").querySelector(".sheet-body").scrollTop = 0;
  scheduleStage();
  (camera ? byId("edName") : byId("edAddress")).focus();
}
function closeEditor() {
  if (!edit) return;
  clearInterval(edit.timer);
  if (edit.probe) edit.probe.abort();
  edit = null;
  drag = null;
  closeSheet(byId("editor"));
}
function renderEditorType() {
  const type = edit.draft.type;
  setText("edAddressLabel", type === "file" ? T.path : T.address);
  byId("edAddress").placeholder = PLACEHOLDERS[type];
  const hints = byId("edHints");
  hints.textContent = "";
  const add = (...parts) => {
    const paragraph = make("p");
    for (const part of parts) paragraph.append(part);
    hints.append(paragraph);
  };
  if (type === "stream") {
    for (const [brand, pattern] of FORMATS) add(T[brand] + "  ", make("code", "", pattern));
    add(T.hintMain);
    add(T.hintVar);
  } else if (type === "snapshot") {
    add(T.hintSnapshot);
    add(T.hintVar);
  } else {
    add(T.hintFile);
  }
}
function renderNameNote() {
  const draft = edit.draft;
  const name = byId("edName").value.trim();
  const note = byId("edNameNote");
  const problem = !NAME.test(name) ? T.nameInvalid : model.cameras.some((camera) => camera.key !== draft.key && camera.name === name) ? T.nameTaken : "";
  const renamed = draft.index !== null && draft.original && name !== draft.original.name;
  note.textContent = problem || (renamed ? T.nameRename : T.nameHint + (draft.index !== null ? " " + T.nameRename : ""));
  note.className = "foot" + (problem || renamed ? " warn" : "");
  return problem;
}
function showAddressProblem(problem) {
  setInvalid(byId("edAddress"), !!problem);
  byId("edAddressNote").hidden = !problem;
  setText("edAddressNote", problem);
}
function renderToolHint() {
  const tool = radioValue("edTool");
  setText("edToolHint", tool === "circle" ? T.toolCircleHint : tool === "ignore" ? T.toolIgnoreHint : T.toolRectHint);
}
function showResult(look, failure) {
  byId("edFound").hidden = !look;
  byId("edFail").hidden = !failure;
  setText("edLook", look || failure ? T.lookAgain : T.look);
  if (look) {
    setText("edFoundText", fmt(T.found, {n: look.count}));
    setText("edFoundFacts", fmt(look.frames > 1 ? T.lookFacts : T.lookFactsOne, {w: look.width, h: look.height, frames: look.frames, s: look.seconds}));
  }
  if (failure) {
    const code = String(failure.error || "");
    setText("edFailText", code + (failure.detail ? "\n" + failure.detail : ""));
    const hint = failureHint(code, failure.detail || "");
    byId("edFailHint").hidden = !hint;
    setText("edFailHint", hint);
  }
}
function failureHint(code, detail) {
  const text = (code + " " + detail).toLowerCase();
  const status = (number) => new RegExp("(^|\\D)" + number + "(\\D|$)").test(text);
  if (code === "NO_FFMPEG") return T.hintFfmpeg;
  if (status(401) || status(403) || /unauthori[sz]ed|authori[sz]ation|forbidden/.test(text)) return T.hint401;
  if (status(404) || status(500) || status(454) || status(461) || status(503) || /not found|setup failed|method setup/.test(text)) return T.hint404;
  if (code === "TIMEOUT" || code === "UNREACHABLE" || /timed out|timeout|refused|no route|unreachable|resolve|name or service|nodename/.test(text)) return T.hintNet;
  if (code === "NOT_A_SNAPSHOT") return T.hintNotSnapshot;
  if (code === "BAD_URL" || /starts with http/.test(text)) return T.hintBadUrl;
  if (code === "DECODE") return T.hintDecode;
  if (code === "UNREADABLE" || code === "NO_FILES" || /no such file/.test(text)) return T.hintNoFile;
  if (/environment variable/.test(text)) return T.hintVarMissing;
  return "";
}
async function lookThrough() {
  if (!edit || edit.probe) return;
  const draft = edit.draft;
  draft.type = radioValue("edType");
  draft.address = byId("edAddress").value.trim();
  if (!draft.address) {
    showAddressProblem(T.addressMissing);
    byId("edAddress").focus();
    return;
  }
  const controller = new AbortController();
  const current = edit;
  current.probe = controller;
  const started = Date.now();
  const tick = () => setText("edElapsed", " · " + Math.round((Date.now() - started) / 1000) + " s");
  tick();
  current.timer = setInterval(tick, 1000);
  byId("edLook").disabled = true;
  byId("edLooking").hidden = false;
  let result;
  try {
    const target = draft.type === "file" ? {type: "file", path: draft.address} : {type: draft.type, url: draft.address};
    const answer = await post("/api/settings/camera", {...target, index: draft.index}, 90000, controller);
    result = "ok" in answer.body ? answer.body : {ok: false, error: answer.body.error || "HTTP " + answer.status};
  } catch (error) {
    result = {ok: false, error: error.name === "AbortError" ? "TIMEOUT" : String(error.message || error)};
  }
  clearInterval(current.timer);
  current.probe = null;
  if (edit !== current) return;  // the sheet closed meanwhile
  byId("edLook").disabled = false;
  byId("edLooking").hidden = true;
  if (result.ok) {
    edit.look = result;
    showResult(result, null);
    showPicture();
  } else {
    showResult(null, result);
  }
}
function showPicture() {
  const current = edit;
  if (current.look) {
    setPicture(current.look.image, current.look.width, current.look.height, current.look.sources, false);
    return;
  }
  setPicture(null);
  const draft = current.draft;
  if (draft.index === null || !draft.original) return;
  // Not looked through yet in this session: the monitor's last picture, if it has one.
  const probe = new Image();
  probe.onload = () => {
    if (edit === current && !current.look) setPicture(probe.src, probe.naturalWidth, probe.naturalHeight, null, true);
  };
  probe.src = "/preview/" + encodeURIComponent(draft.original.name) + ".jpg?t=" + Date.now();
}
function setPicture(source, width, height, sources, preview) {
  edit.picture = source ? {width, height, sources: sources || null} : null;
  const stage = byId("stage");
  stage.hidden = !source;
  byId("stageEmpty").hidden = !!source;
  if (source) {
    byId("stageImg").src = source;
    stage.style.aspectRatio = width + " / " + height;
    stage.style.width = "min(100%, " + (62 * width / height).toFixed(2) + "vh)";
    byId("stageSvg").setAttribute("viewBox", "0 0 " + width + " " + height);
  }
  setText("edPictureNote", source && preview ? T.previewNote : "");
  renderStage();
}
// The outline as drawn so far, with the shape being dragged.
function outlineNow() {
  const draft = edit.draft;
  const outline = {rectangle: draft.rectangle, circle: draft.circle, exclude: draft.exclude};
  const shape = drag && shapeOf(drag);
  if (!shape) return outline;
  if (drag.tool === "rect") return {rectangle: shape, circle: null, exclude: draft.exclude};
  if (drag.tool === "circle") return {rectangle: null, circle: shape, exclude: draft.exclude};
  return {...outline, exclude: [...draft.exclude, shape]};
}
function shapeOf(current) {
  const [x0, y0] = current.start, [x1, y1] = current.end;
  if (current.tool === "circle") {
    const {width, height} = edit.picture;
    // The radius is a fraction of the picture's shorter side.
    const radius = Math.min(1, Math.hypot((x1 - x0) * width, (y1 - y0) * height) / Math.min(width, height));
    return radius < 0.01 ? null : [r3(x0), r3(y0), r3(radius)];
  }
  const box = [r3(Math.min(x0, x1)), r3(Math.min(y0, y1)), r3(Math.max(x0, x1)), r3(Math.max(y0, y1))];
  return box[2] - box[0] < 0.01 || box[3] - box[1] < 0.01 ? null : box;
}
function inSky(x, y, outline, width, height) {
  const inside = ([x0, y0, x1, y1]) => x >= x0 && x < x1 && y >= y0 && y < y1;
  if (outline.rectangle && !inside(outline.rectangle)) return false;
  if (outline.circle) {
    const [cx, cy, radius] = outline.circle;
    if (((x - cx) * width) ** 2 + ((y - cy) * height) ** 2 > (radius * Math.min(width, height)) ** 2) return false;
  }
  return !outline.exclude.some(inside);
}
function scheduleStage() {
  if (!frame) frame = requestAnimationFrame(renderStage);
}
function renderStage() {
  frame = 0;
  if (!edit) return;
  const outline = outlineNow();
  byId("edWhole").disabled = !(edit.draft.rectangle || edit.draft.circle);
  byId("edClearIgnore").disabled = !edit.draft.exclude.length;
  const picture = edit.picture;
  setText("stageEmpty", picture ? "" : T.noPicture + " (" + outlineSummary(edit.draft) + ")");
  if (!picture) { setText("edCount", ""); return; }
  const {width, height} = picture;
  const shown = byId("stage").getBoundingClientRect();
  const unit = width / Math.max(shown.width, 1);
  const n = (value) => value.toFixed(1);
  const box = ([x0, y0, x1, y1]) => `x="${n(x0 * width)}" y="${n(y0 * height)}" width="${n((x1 - x0) * width)}" height="${n((y1 - y0) * height)}"`;
  const round = ([cx, cy, radius]) => `cx="${n(cx * width)}" cy="${n(cy * height)}" r="${n(radius * Math.min(width, height))}"`;
  let defs = "", body = "";
  if (outline.rectangle || outline.circle || outline.exclude.length) {
    // Darken what is outside the sky: the mask is white where the shade shows.
    let sky = `<rect width="${width}" height="${height}" fill="#000"/>`;
    if (outline.rectangle && outline.circle) {
      defs += `<clipPath id="skyClip"><circle ${round(outline.circle)}/></clipPath>`;
      sky = `<rect ${box(outline.rectangle)} fill="#000" clip-path="url(#skyClip)"/>`;
    } else if (outline.rectangle) {
      sky = `<rect ${box(outline.rectangle)} fill="#000"/>`;
    } else if (outline.circle) {
      sky = `<circle ${round(outline.circle)} fill="#000"/>`;
    }
    const ignored = outline.exclude.map((each) => `<rect ${box(each)} fill="#fff"/>`).join("");
    defs += `<mask id="shade" maskUnits="userSpaceOnUse" x="0" y="0" width="${width}" height="${height}"><rect width="${width}" height="${height}" fill="#fff"/>${sky}${ignored}</mask>`;
    body += `<rect width="${width}" height="${height}" fill="#000" fill-opacity="0.58" mask="url(#shade)"/>`;
  }
  if (outline.rectangle) body += `<rect class="sky" ${box(outline.rectangle)}/>`;
  if (outline.circle) body += `<circle class="sky" ${round(outline.circle)}/>`;
  body += outline.exclude.map((each) => `<rect class="ignore" ${box(each)}/>`).join("");
  let counted = 0;
  if (picture.sources) {
    const radius = 3.2 * unit;
    let inside = "", outside = "";
    for (const [x, y] of picture.sources) {
      const ring = `M${n(x * width - radius)} ${n(y * height)}a${n(radius)} ${n(radius)} 0 1 0 ${n(2 * radius)} 0a${n(radius)} ${n(radius)} 0 1 0 ${n(-2 * radius)} 0`;
      if (inSky(x, y, outline, width, height)) { inside += ring; counted += 1; } else { outside += ring; }
    }
    body += `<path class="src out" d="${outside}"/><path class="src in" d="${inside}"/>`;
  }
  byId("stageSvg").innerHTML = `<defs>${defs}</defs>${body}`;
  setText("edCount", picture.sources ? fmt(T.counted, {n: counted, total: picture.sources.length}) : "");
  const marks = byId("stageXs");
  marks.textContent = "";
  if (!drag) {
    edit.draft.exclude.forEach((each, index) => {
      const remove = make("button", "x", "×");
      remove.type = "button";
      remove.setAttribute("aria-label", T.removeBox);
      remove.title = T.removeBox;
      remove.style.left = `calc(${(each[2] * 100).toFixed(2)}% - 28px)`;
      remove.style.top = `calc(${(each[1] * 100).toFixed(2)}% + 4px)`;
      remove.onclick = () => {
        edit.draft.exclude.splice(index, 1);
        renderStage();
        (byId("stageXs").querySelector(".x") || byId("edClearIgnore")).focus();
      };
      marks.append(remove);
    });
  }
}
function stagePoint(event) {
  const shown = byId("stage").getBoundingClientRect();
  return [clamp((event.clientX - shown.left) / shown.width, 0, 1), clamp((event.clientY - shown.top) / shown.height, 0, 1)];
}
function endDrag(event, keep) {
  if (!drag || event.pointerId !== drag.pointer) return;
  drag.end = stagePoint(event);
  const shape = keep && shapeOf(drag);
  if (shape) {
    const draft = edit.draft;
    if (drag.tool === "rect") { draft.rectangle = shape; draft.circle = null; }
    else if (drag.tool === "circle") { draft.circle = shape; draft.rectangle = null; }
    else draft.exclude.push(shape);
  }
  drag = null;
  scheduleStage();
}
function doneEditor() {
  const draft = edit.draft;
  draft.name = byId("edName").value.trim();
  draft.type = radioValue("edType");
  draft.address = byId("edAddress").value.trim();
  const nameProblem = renderNameNote();
  const addressProblem = !draft.address ? T.addressMissing
    : draft.type === "snapshot" && !/^(https?:\/\/|\$\{)/i.test(draft.address) ? T.snapshotHttp : "";
  setInvalid(byId("edName"), !!nameProblem);
  showAddressProblem(addressProblem);
  if (nameProblem || addressProblem) {
    byId(nameProblem ? "edName" : "edAddress").focus();
    return;
  }
  if (edit.look) looks.set(draft.key, edit.look);
  if (edit.camera) Object.assign(edit.camera, draft);
  else model.cameras.push(draft);
  cameraErrors.delete(draft.key);
  closeEditor();
  renderCameras();
  refresh();
  focusCamera(draft.key);
}
function focusCamera(key) {
  const button = key && byId("cameraList").querySelector(`button[data-key="${key}"]`);
  (button || byId("addCamera")).focus({preventScroll: true});
}
async function removeCamera() {
  const camera = edit.camera;
  const yes = await dialog({title: fmt(T.removeTitle, {name: camera.name}), note: T.removeNote, ok: T.remove, danger: true});
  if (!yes || !edit || edit.camera !== camera) return;
  model.cameras = model.cameras.filter((each) => each !== camera);
  looks.delete(camera.key);
  cameraErrors.delete(camera.key);
  closeEditor();
  renderCameras();
  refresh();
  focusCamera(null);
}

// ---- Events ----
function edited(event) {
  if (event && event.target) setInvalid(event.target, false);
  refresh();
}
const on = (id, type, handler) => byId(id).addEventListener(type, handler);
on("siteName", "input", (event) => { model.site.name = event.target.value; edited(event); });
on("lat", "input", (event) => { model.site.latitude = event.target.value; edited(event); });
on("lon", "input", (event) => { model.site.longitude = event.target.value; edited(event); });
radios("tolerance").forEach((input) => input.addEventListener("change", () => { model.tolerance = input.value; refresh(); }));
on("onClear", "change", (event) => { model.reminders.onClear = event.target.checked; refresh(); });
on("onClearLost", "change", (event) => { model.reminders.onClearLost = event.target.checked; refresh(); });
on("repeat", "input", (event) => { model.reminders.repeat = event.target.value; refresh(); });
on("onCameraLost", "change", (event) => { model.reminders.onCameraLost = event.target.checked; refresh(); });
on("shareLan", "change", (event) => { model.share = event.target.checked ? "lan" : "local"; refresh(); });

function choosePreset(provider) {
  const mail = model.email;
  mail.provider = provider;
  if (PROVIDERS[provider]) [mail.host, mail.port, mail.security] = [PROVIDERS[provider][0], String(PROVIDERS[provider][1]), PROVIDERS[provider][2]];
}
on("mailOn", "change", (event) => {
  model.email.enabled = event.target.checked;
  if (model.email.enabled && !model.email.provider) choosePreset(LANG === "zh" ? "qq" : "gmail");
  renderMail();
  refresh();
  if (model.email.enabled) byId("mailUser").focus();
});
radios("provider").forEach((input) => input.addEventListener("change", () => { choosePreset(input.value); renderMail(); refresh(); }));
radios("security").forEach((input) => input.addEventListener("change", () => { model.email.security = input.value; refresh(); }));
on("mailHost", "input", (event) => { model.email.host = event.target.value; edited(event); });
on("mailPort", "input", (event) => { model.email.port = event.target.value; edited(event); });
on("mailUser", "input", (event) => {
  model.email.username = event.target.value;
  byId("mailTo").placeholder = event.target.value.trim() || T.mailToPh;
  edited(event);
});
on("mailPass", "input", (event) => { model.email.password = event.target.value; edited(event); });
on("mailTo", "input", (event) => { model.email.to = event.target.value; edited(event); });

on("pushOpen", "click", () => {
  checkRadio("pushService", model.push.enabled ? model.push.service : "wxpusher");
  byId("pushForm").hidden = false;
  renderPush();
  byId("pushToken").value = "";
  setInvalid(byId("pushToken"), false);
  renderPushSteps();
  byId("pushToken").focus();
});
radios("pushService").forEach((input) => input.addEventListener("change", renderPushSteps));
on("pushCancel", "click", closePushForm);
async function savePush(token, service) {
  const result = byId("pushResult");
  result.className = "";
  result.textContent = T.sending;
  let answer;
  try {
    answer = await post("/api/push", {token, service}, 30000);
  } catch (error) {
    result.className = "bad";
    result.textContent = T.pushError + (error.message || error);
    return;
  }
  const body = answer.body;
  if (!answer.ok) {
    result.className = "bad";
    result.textContent = T.pushError + (body.error || "HTTP " + answer.status);
    return;
  }
  if (body.notices) model.push = {enabled: !!body.notices.push, service: body.notices.pushService || service};
  closePushForm();
  result.className = !token || body.ok ? "good" : "bad";
  result.textContent = !token ? T.pushOffSaved : body.ok ? T.pushSaved : T.pushFailed + body.error;
  refresh();
}
on("pushSave", "click", () => {
  const token = byId("pushToken").value.trim();
  if (!token || /\s/.test(token)) {
    setInvalid(byId("pushToken"), true);
    byId("pushResult").className = "bad";
    setText("pushResult", T.pushMissing);
    byId("pushToken").focus();
    return;
  }
  savePush(token, radioValue("pushService") || "wxpusher");
});
on("pushToken", "keydown", (event) => { if (event.key === "Enter") byId("pushSave").click(); });
on("pushToken", "input", (event) => setInvalid(event.target, false));
on("pushOff", "click", () => savePush("", model.push.service));

on("testBtn", "click", async () => {
  testing = true;
  renderTest();
  const box = byId("testResult");
  box.replaceChildren(line(T.sending, "note"));
  try {
    const answer = await post("/api/notify/test", {}, 60000);
    const results = answer.body.results || {};
    const lines = [];
    if ("mail" in results) lines.push(results.mail ? line(T.testMailFailed + results.mail, "bad") : line(T.testMailOk, "good"));
    if ("push" in results) lines.push(results.push ? line(T.testPushFailed + results.push, "bad") : line(T.testPushOk, "good"));
    if (!answer.ok) lines.push(line(String(answer.body.error || "HTTP " + answer.status), "bad"));
    box.replaceChildren(...(lines.length ? lines : [line(T.testNone, "note")]));
  } catch (error) {
    box.replaceChildren(line(T.saveOffline + (error.message || error), "bad"));
  }
  testing = false;
  renderTest();
  // Disabled while sending, the button lost the focus: give it back.
  if (document.activeElement === document.body) byId("testBtn").focus({preventScroll: true});
});

async function sendCode(code) {
  const result = byId("codeResult");
  let answer;
  try {
    answer = await post("/api/control-code", {code}, 15000);
  } catch (error) {
    answer = {ok: false, body: {error: String(error.message || error)}};
  }
  if (!answer.ok) {
    result.className = "bad";
    result.textContent = answer.status === 400 ? T.codeInvalid : T.saveFailed + (answer.body.error || "HTTP " + answer.status);
    return;
  }
  model.codeSet = !!(answer.body.viewer && answer.body.viewer.codeSet);
  renderCode();
  result.className = "good";
  result.textContent = code ? T.codeSaved : T.codeCleared;
}
on("codeOpen", "click", async () => {
  const code = await dialog({title: T.code, note: T.codeHint, input: {type: "password", maxLength: 32}, validate: (value) => (CODE.test(value) ? "" : T.codeInvalid)});
  if (code) await sendCode(code);
});
on("codeClear", "click", () => sendCode(""));

on("saveBtn", "click", save);
on("loadRetry", "click", () => { byId("loading").hidden = false; byId("loadError").hidden = true; load(false); });
on("step1", "click", () => {
  byId("secSite").scrollIntoView({behavior: "smooth", block: "start"});
  byId(model.site.latitude.trim() ? "siteName" : "lat").focus({preventScroll: true});
});
on("step2", "click", () => {
  if (!model.cameras.length) openEditor(null);
  else byId("secCameras").scrollIntoView({behavior: "smooth", block: "start"});
});
on("step3", "click", () => {
  byId("secReminders").scrollIntoView({behavior: "smooth", block: "start"});
  byId("pushOpen").focus({preventScroll: true});
});

on("edName", "input", (event) => { setInvalid(event.target, false); renderNameNote(); });
on("edName", "keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); byId("edAddress").focus(); } });
on("edAddress", "input", () => showAddressProblem(""));
on("edAddress", "keydown", (event) => { if (event.key === "Enter") { event.preventDefault(); lookThrough(); } });
radios("edType").forEach((input) => input.addEventListener("change", () => { edit.draft.type = input.value; renderEditorType(); }));
radios("edTool").forEach((input) => input.addEventListener("change", renderToolHint));
on("edLook", "click", lookThrough);
on("edWhole", "click", () => { edit.draft.rectangle = null; edit.draft.circle = null; renderStage(); });
on("edClearIgnore", "click", () => { edit.draft.exclude = []; renderStage(); });
on("edCancel", "click", closeEditor);
on("edDone", "click", doneEditor);
on("edRemove", "click", removeCamera);

const stage = byId("stage");
stage.addEventListener("pointerdown", (event) => {
  if (!edit || !edit.picture || event.button !== 0 || event.target.closest(".x")) return;
  event.preventDefault();
  const point = stagePoint(event);
  drag = {tool: radioValue("edTool") || "rect", start: point, end: point, pointer: event.pointerId};
  stage.setPointerCapture(event.pointerId);
  scheduleStage();
});
stage.addEventListener("pointermove", (event) => {
  if (!drag || event.pointerId !== drag.pointer) return;
  drag.end = stagePoint(event);
  scheduleStage();
});
stage.addEventListener("pointerup", (event) => endDrag(event, true));
stage.addEventListener("pointercancel", (event) => endDrag(event, false));
new ResizeObserver(() => scheduleStage()).observe(stage);

document.addEventListener("keydown", (event) => {
  const top = sheets[sheets.length - 1];
  if (event.key === "Escape") {
    if (drag) {
      try { stage.releasePointerCapture(drag.pointer); } catch (error) { /* already released */ }
      drag = null;
      scheduleStage();
    } else if (top) {
      top.cancel();
    } else if (!byId("pushForm").hidden) {
      byId("pushCancel").click();
    }
    event.preventDefault();
    return;
  }
  if (event.key === "Tab" && top) keepFocusIn(top.root, event);
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "s") {
    event.preventDefault();
    if (!top) save();
  }
});
window.addEventListener("beforeunload", (event) => {
  if (isDirty() && phase === "idle") {
    event.preventDefault();
    event.returnValue = "";
  }
});
new IntersectionObserver(([entry]) => byId("barTitle").classList.toggle("shown", !entry.isIntersecting),
  {rootMargin: "-60px 0px 0px 0px"}).observe(byId("largeTitle"));
load(false);
</script>
</body>
</html>
"""


def settings_page(language: str, version: str) -> bytes:
    """The Settings page in ``language`` ("zh" or "en"), showing ``version``."""

    language = language if language in _TEXTS else "en"
    texts = _TEXTS[language]
    # The share of the sky with stars that opens the roof, and of a clear night's stars that is not thin cloud, in %.
    tolerance = {
        name: [round(CLOUD_TOLERANCE[name][0] * 100), round(THIN_CLOUD_TOLERANCE[name][0] * 100)]
        for name in CLOUD_TOLERANCE
    }
    return (
        _PAGE.replace("__LANG__", language)
        .replace("__TITLE__", texts["docTitle"])
        .replace("__VERSION__", json.dumps(version))
        .replace("__TOLERANCE__", json.dumps(tolerance))
        .replace("__TEXTS__", json.dumps(texts, ensure_ascii=False))
    ).encode("utf-8")
