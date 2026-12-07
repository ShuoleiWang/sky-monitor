<p align="center">
  <img src="docs/images/app-icon.png" width="112" alt="">
</p>

<h1 align="center">Sky Monitor</h1>

<p align="center">
  <b>让天空相机来判断什么时候能开顶。</b><br>
  Sky Monitor 盯着远程天文台的天空相机数星星，告诉你（也告诉 N.I.N.A.）
  什么时候可以开顶、什么时候可以拍摄。
</p>

<p align="center">
  <a href="https://github.com/ShuoleiWang/sky-monitor/actions/workflows/ci.yml"><img src="https://github.com/ShuoleiWang/sky-monitor/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="https://github.com/ShuoleiWang/sky-monitor/releases"><img src="https://img.shields.io/github/v/release/ShuoleiWang/sky-monitor?include_prereleases&sort=semver" alt="Release"></a>
  <img src="https://img.shields.io/badge/platform-Windows-informational" alt="Windows">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT 许可证"></a>
  <br>
  <a href="README.md">English</a>
</p>

![晴夜的状态页（合成的星空）](docs/images/status-page-zh.jpg)

## 它能做什么

- **像人看实时画面一样，靠星星判断。** 它数的是随天空移动、分布在画面各处的星。飘过几朵云不会挡住开顶；让所有星都变暗的薄云会。
- **出问题就按“不能开顶”处理。** 没有画面、相机卡住、天亮、程序出错、电脑停了——任何一条看不到天空的路径，结论都是“不要开顶”。
- **接得上你的软件。** 两个 ASCOM Alpaca SafetyMonitor 设备：*可以开顶* 和 *可以拍摄*，N.I.N.A.、Voyager、SGP、ACP 等能读安全监视器的软件都能用。
- **会提醒你。** 可以开顶时发微信或邮件，每半小时重发一次，直到你点 *已读* 或 *已开顶*；天空变差、相机没有画面时也会提醒。
- **在浏览器里设置。** 粘贴相机地址，看一眼画面，在画面上框出天空，保存。不用改配置文件。
- **今晚的天气预报，用本站的实测来检验。** 五个数值模式加 7Timer，每晚都拿相机实际看到的云量给每个来源打分。
- **视宁度记录**：从你自己拍的 light 帧里逐晚测出来。
- **对小机器友好。** 1080p 相机每次查看约 0.15 秒计算量，白天空闲，工控机就够用。

## 安装

**Windows 10 / 11。** 从 [Releases](https://github.com/ShuoleiWang/sky-monitor/releases) 下载 `SkyMonitor-Setup-<版本>.exe` 运行即可，不需要管理员权限。安装程序暂时还没有代码签名，Windows SmartScreen 可能会拦一下：点 *更多信息*，再点 *仍要运行*。

第一次启动时，Sky Monitor 会在浏览器里打开 **设置**：

1. **天文台：** 名字和坐标（`26.70` 或 `26°42′N` 都可以）。
2. **相机：** 粘贴相机地址——大多数监控相机是这样的 RTSP 地址：`rtsp://用户名:密码@192.168.1.64:554/Streaming/Channels/101`——然后点 *试拍一张*。在画面上框出天空的部分，再把时间水印和屋檐框掉。
3. **提醒：** 用微信扫码开通微信推送，或者填一个邮箱。

<p align="center">
  <img src="docs/images/settings-zh.jpg" width="640" alt="设置：在相机画面上框出天空、框掉时间水印（合成的星空）">
</p>

保存后，它从黄昏开始监测。托盘图标绿色表示可以开顶，红色表示不要开顶；白天、刚启动、已标记开顶和程序停止时是灰色。右键菜单可以打开状态页和设置。

**从源码安装**（Python 3.11 或更高版本）：

```bash
python -m pip install "sky-monitor[ffmpeg,tray] @ git+https://github.com/ShuoleiWang/sky-monitor"
sky-monitor run
```

然后打开 <http://127.0.0.1:11112/settings>。`ffmpeg` 这个附加项会装上一个 ffmpeg；如果 `PATH` 里已经有 `ffmpeg`，可以不装。

## 连接 N.I.N.A.

Sky Monitor 在 `127.0.0.1:11112` 上提供设备。在 N.I.N.A. 的设备页里通过 ASCOM Alpaca 自动发现选择安全监视器：控制屋顶选 **Sky Monitor - roof may open**，要在有云时暂停拍摄就选 **Sky Monitor - imaging may run**。在高级序列里配合 *Wait until safe*（等到安全）和 *Loop while safe*（安全时循环）使用。没有客户端连接时、监测结果过期时，设备都报“不安全”。详细步骤和其他软件见 [docs/nina.zh-CN.md](docs/nina.zh-CN.md)。

## 怎样判断

一次查看是一段很短的采集，分前后两半各自叠加。星点要满足：前后两半里都找得到；下一次查看时，在天空转动把它带到的位置上再次找到；不固定在画面上某一处（热像素、灯、时间水印会被学习并忽略）。画面里的天空被分成格子，每格大约五颗星，有星格子所占的比例就是*覆盖率*。一次查看的*天空质量*取三者中最低的：覆盖率、星数与最低星数之比、透明度（星数与晴夜之比，见下）。

- 十分钟里天空质量平均达到 70%、且没有一次低于 40%，就可以开顶（`cloud_tolerance` 宽松为 55%，严格为 85%）。连续两次多云、两分钟拿不到能用的画面、半小时没有一次晴、天亮、电脑时钟跳变，都会关顶。
- 每台相机从其他晴朗的暗夜（至少两晚，今晚不算）学习每一刻钟恒星时能看到多少颗星。一次查看低于这个数的 65%（已考虑暮光和月光；宽松为 55%，严格为 75%）就是薄云：不开顶，拍摄暂停。
- 拍摄还要求当前这次查看是晴的、太阳低于 −12°；明亮的月亮会降低晴空必须看到的星数。

完整说明和每个数字见 [docs/how-it-works.zh-CN.md](docs/how-it-works.zh-CN.md)。

## 文档

| 指南 | 内容 |
|---|---|
| [工作原理](docs/how-it-works.zh-CN.md) | 星点、天区格子、等待时间、薄云、月亮、出错即关顶 |
| [N.I.N.A. 和其他软件](docs/nina.zh-CN.md) | 安全监视器设备、自动发现、序列指令 |
| [配置文件](docs/configuration.md)（英文） | `sky-monitor.toml` 的每一项设置和示例 |
| [故障排查](docs/troubleshooting.zh-CN.md) | 从相机报错到收不到提醒：现象、原因、解决办法 |
| [验证](docs/validation.zh-CN.md) | 哪些已经在真实夜晚上检验过，哪些还没有 |
| [架构](docs/architecture.md)（英文） | 模块、接口约定和后续方向 |

命令行，适合脚本和服务器：

```bash
sky-monitor run                 # 一直监测到停止；页面在 127.0.0.1:11112
sky-monitor status              # 正在运行的监测结果；退出码 0 安全，1 不安全，2 没有最新结果
sky-monitor doctor              # 检查 ffmpeg、太阳和月亮，并用每台相机看一次
sky-monitor analyze <图片、视频或 rtsp://...> --out marked.jpg   # 看一次能看到什么
sky-monitor roof opened|cancel|read|status   # 今晚的标记
sky-monitor forecast | seeing | calibrate | test-email | test-push
```

## 现状

Alpha 版（0.1.0）。自 2026 年 10 月起在一座远程天文台上运行，读一台朝西北的监控相机；薄云规则用主镜六个夜晚的拍摄帧回放检验过（见[验证](docs/validation.zh-CN.md)）。在记录到更多种天空和相机之前，请把它的结论当作参考，并看一眼页面上的相机画面。

相机看得到云、雾和沾水的镜头，但测不了风和湿度，也测不到刚落下的雨点。请在屋顶控制器上保留硬件雨水传感器：Sky Monitor 判断什么时候值得开顶，传感器负责保护设备。

## 参与

最有帮助的是附带页面上相机画面的问题报告，以及晴夜、多云、薄雾、月夜的录像。见 [CONTRIBUTING.md](CONTRIBUTING.md)；安全问题见 [SECURITY.md](SECURITY.md)。MIT 许可证。
