# 故障排查

本文从你看到的现象出发，给出原因和解决办法：设置错误、相机错误、看起来不对的判定、预报、视宁度记录、提醒、状态页、设置的保存和安全设备。

[English](troubleshooting.md) · 中文

命令输出的错误信息、日志，以及相机的错误信息（`status.json` 中的 `detail`）都只有英文，本文原样引用；状态页、提醒和 `status.json` 中的 `message` 按 `language` 设置显示中文或英文。

## 先看哪里

- **状态页**（工控机上的 `http://127.0.0.1:11112/`）。没有判定的相机，画面上显示 *无判定 · 代码*，下面是错误信息；画面本身是最后收到的那一张。预报的来源表列出每个来源的错误；靠近底部的两行是最近一次邮件和微信推送；最下面一行写着设置文件的位置。
- **`status.json`**（在数据文件夹中）：每台相机的 `verdict`、`reason` 和 `detail`（错误信息）。`history/<date>.jsonl` 为每一次查看记下同样的内容。
- **`sky-monitor doctor`**：ffmpeg、此刻的太阳和月亮、每台相机查看一次的结果，以及端口是否被占用。一台相机都没有时，它会报告问题。
- **设置页**（工控机状态页上的“设置”）：“试拍一张”会试一下相机地址，显示画面，或者显示错误和提示（见[测试相机地址](#测试相机地址)）。
- **日志**：数据文件夹中的 `sky-monitor.log`。数据文件夹是设置文件旁边的 `sky-monitor-data`，安装版就是 `%LOCALAPPDATA%\Sky Monitor\sky-monitor-data\sky-monitor.log`。`run` 和 `tray` 会写日志；它最多 2 MB，另保留三个旧文件（`.1` 到 `.3`），加 `--verbose` 会写得更详细。日志记下每一次的结果、端口、邮件和推送的失败、分析出错及其 traceback，以及预报和视宁度的问题。相机的错误信息不在日志里：它在状态页、`status.json` 和 `doctor` 中。
- **`sky-monitor analyze <地址或文件> --out test.jpg`**：在监测程序之外试一个相机地址（见[测试相机地址](#测试相机地址)）。

命令会像托盘程序一样自己找到设置文件（[位置见设置参考（英文）](configuration.md#the-file)），所以在安装版的命令行窗口（开始菜单中的 *Sky Monitor 命令行 (console)*）里，直接输入 `sky-monitor doctor` 就行；`--config <文件>` 用来指定另一个文件。

## 原因代码

相机的 `reason`：

| 代码 | 判定 | 含义 |
|---|---|---|
| `CLEAR` | `CLEAR` | 有星的天区足够大，星也足够多。 |
| `PARTLY_CLOUDY` | `PARTLY` | 只有部分天区有星，或者星数不到最低星数。 |
| `THIN_CLOUD` | `PARTLY` | 到处都有星，但比此时的晴夜少。 |
| `FEW_STARS` | `CLOUDY` | 星太少：不到最低星数的 40%，或者不到晴夜星数的 35%。 |
| `LOW_COVERAGE` | `CLOUDY` | 有星的天区太小。 |
| `CONFIRMING` | `UNKNOWN` | 启动或中断之后的第一次查看；下一次查看确认星点。 |
| `WARMING_UP` | `UNKNOWN` | 正在学习固定亮点，第一次启动后约 15 分钟。 |
| `TOO_BRIGHT` | `UNKNOWN` | 一半以上的天空被亮光淹没。 |
| `DAYLIGHT` | `UNKNOWN` | 没有查看：太阳太高。 |
| `ROOF_OPENED` | `UNKNOWN` | 没有查看：已标记开顶，当晚的监测已暂停。 |
| `NO_FFMPEG` | `UNKNOWN` | 找不到 ffmpeg 程序：`ffmpeg not found at <path>`，或 `install ffmpeg and put it on PATH ...`。 |
| `NO_FRAMES` | `UNKNOWN` | ffmpeg 没有交出任何一帧。详细信息是 ffmpeg 自己错误输出的末尾，或 `ffmpeg exited with status N`。 |
| `TIMEOUT` | `UNKNOWN` | `no frame within N s`（stream）或 `no picture within N s`（snapshot）。 |
| `CANCELLED` | `UNKNOWN` | 查看过程中，监测程序正在停止。 |
| `BAD_URL` | `UNKNOWN` | snapshot 地址不是以 `http://` 或 `https://` 开头。 |
| `HTTP_<code>` | `UNKNOWN` | snapshot 相机返回了 HTTP 错误：`HTTP_401` 是用户名或密码不对，`HTTP_404` 是路径不对。 |
| `UNREACHABLE` | `UNKNOWN` | 连不上 snapshot 相机。 |
| `NOT_A_SNAPSHOT` | `UNKNOWN` | 这个地址给出的是视频流；请用 `type = "stream"`。 |
| `TOO_LARGE` | `UNKNOWN` | 快照大于 64 MB。 |
| `DECODE` | `UNKNOWN` | 不是可读的图片，或者小于 32 像素。 |
| `UNREADABLE` | `UNKNOWN` | `file` 相机的文件或文件夹无法读取。 |
| `NO_FILES` | `UNKNOWN` | `file` 相机的文件夹里没有图片。 |
| `STALE` | `UNKNOWN` | `the picture has not changed for N s`：画面 N 秒没有变化。 |
| `ANALYSIS_ERROR` | `UNKNOWN` | 分析出错；日志里有它的 traceback。 |

`status.json` 中站点的 `reason`，以及中文消息的开头：

| 代码 | 消息 | 顶 |
|---|---|---|
| `DAYLIGHT` | 天还没黑：太阳高度 …… | 保持关闭 |
| `WAITING` | 已观察 x/10 分钟……（有薄云时为“有薄云：……”） | 保持关闭 |
| `RAIN_FORECAST` | 天空已达标，但预报 …… 小时内有雨 | 保持关闭 |
| `CLEAR` | 天空晴朗：可以开顶…… | 可以开顶 |
| `PARTLY_CLOUDY` | 部分有云：不要开顶。（或“有薄云：……”） | 保持关闭 |
| `CLOUDY` | 看不到足够的星（有云、起雾或镜头有水）…… | 保持关闭 |
| `NO_DATA` | 没有可用的相机数据……（所有相机都还在确认星点或学习时为“正在准备……”） | 保持关闭 |
| `PARTLY_HOLDING` | 部分有云：顶可保持打开，建议暂停拍摄。（或“有薄云：……”） | 保持打开 |
| `CLOUDY_HOLDING` | 星点消失；下一次仍看不到就关顶。 | 保持打开 |
| `NO_DATA_HOLDING` | 相机暂无数据；短时间内不恢复就关顶。 | 保持打开 |
| `ROOF_OPENED` | 已标记开顶：今晚不再监测，也不再发邮件…… | 不安全 |
| `STOPPED` | 监测程序未运行：不要开顶。 | 不安全 |
| `NOT_SET_UP` | 还没有设置相机：请在本页的“设置”里添加相机。 | 不安全 |
| `MONITOR_ERROR` | 本轮监测出错：不要开顶。 | 不安全 |

消息中，每台没有判定的相机显示为 `<名称>：无数据（<代码>）`。

## 监测程序无法启动

### 设置错误

监测程序打印 `sky-monitor: settings: <出错的地方>`（安装版的托盘程序会弹出对话框显示）然后退出：

| 消息 | 原因和解决办法 |
|---|---|
| `camera[0].url: the environment variable SKY_CAMERA_PASSWORD is not set` | 地址里的密码取自一个程序读不到的环境变量，比如把模板里的示例相机原样取消了注释。为你的账户设置这个变量，再重新启动程序；或者直接把密码写进地址（[设置参考（英文）](configuration.md#secrets-from-environment-variables)）。 |
| `sky-monitor.toml: Invalid hex value (at line N, column M)` 或 `Unescaped '\' in a string (at line N, column M)` | 双引号里的 Windows 路径含有反斜杠。改用 `/`，或改用单引号。有些组合（比如 `\t`、`\n`）不会报错，却会悄悄改掉路径。 |
| `sky-monitor.toml: <其他 TOML 错误> (at line N, column M)` | 文件在那一处不是有效的 TOML：少了引号或 `=`，或者同一项设置写了两次。 |
| `decision: unknown setting(s): open_after_minute` | 设置项名称拼错了，或者放错了节。写在 `[site]` 下面的顶层设置（比如 `ffmpeg`）会被当成 `[site]` 的设置：`site: unknown setting(s): ffmpeg`。 |
| `camera: expected a list` | `[camera]` 只写了一层方括号；应写 `[[camera]]`。 |
| `analysis.clear_coverage: expected a number` | 数字加了引号，或者写成了文字。 |
| `decision.interval_seconds: 5.0 is outside 10.0 .. 600.0`、`analysis.min_stars: 3 is below 5` | 超出范围。 |
| `camera[0].name: use letters, digits, '-' and '_' (it names files)` | 名称里有空格、点或汉字；名称会用作文件名。 |
| `site: give both latitude and longitude, or neither` | 只填了一个坐标。 |
| `email: host and to are required when enabled` / `push: token is required when enabled` | 打开了邮件或推送，却没有填服务器、收件人或令牌。 |
| `sky-monitor.toml: No such file or directory` | 命令查找的地方没有设置文件（[位置见设置参考（英文）](configuration.md#the-file)）：`--config` 或 `SKY_MONITOR_CONFIG` 指向的文件不存在，或者还没有写过设置文件。先启动一次托盘程序，它会写一个；或者运行 `sky-monitor init`。 |

### 端口被占用

日志里 30 秒内反复出现 `port 127.0.0.1:11112 is busy (...); trying again`，之后是 `cannot serve on 127.0.0.1:11112: ... (is it already running?)`。`sky-monitor doctor` 显示 `Alpaca port 11112: in use (a running monitor holds it)`。

- **已经有一个监测程序在运行**：随 Windows 启动的托盘程序，加上命令行里的一个 `sky-monitor run`；或者开了两个托盘程序。退出其中一个（托盘菜单中的 *退出*；命令行中按 Ctrl+C）。
- **别的程序占用了这个端口**：在 `[alpaca]` 下改用另一个 `port`。

监测程序刚停止时，它的端口可能还会被占用一小会儿；30 秒的重试足以等过这段时间。

## 相机错误

### NO_FRAMES：ffmpeg 读不到视频流

详细信息是 ffmpeg 自己错误输出的末尾，其中的密码换成了 `***`。

- **`method SETUP failed: 500 Internal Server Error`。** 相机或录像机（NVR）接受了地址和密码，却拒绝发送视频流。通常是因为：
  - 这个通道在录像机上已离线：相机断电、断网，或者丢了 IP 地址。看看录像机自己的实时画面；
  - 打开的视频流太多：相机和录像机同时只能提供有限的几路。关掉厂商的应用、浏览器里的画面，以及其他读取同一通道的程序；或者改为直接读取相机自己的地址，不经过录像机；
  - 录像机需要重启：停电之后或长时间运行之后，有些录像机会一直拒绝，直到重启。
- **`401 Unauthorized`。** 用户名或密码不对，或者环境变量里存的是另一个值。密码中的 `@`、`/`、`:`、`#` 等字符会破坏地址：在相机或录像机上给监测程序单独建一个只能查看的用户，密码只用字母和数字。有些相机在多次输错密码后，会把账户锁定一段时间。
- **`404 Not Found`**，或 `DESCRIBE` 之后的其他 4xx 错误：端口后面的路径不适用于这台相机；查说明书中的主码流地址。
- **`Connection refused`**：那个端口上没有服务在监听（RTSP 被关闭了，或者用的是别的端口）。**`Connection timed out`**、**`No route to host`**：地址不对、相机关着，或者电脑在另一个网络或 VPN 里。Windows 版的 ffmpeg 可能只报一个错误编号。
- **`TIMEOUT`，`no frame within 33 s`**：视频流打开了，但一帧也没有来：网络慢、相机上设置的关键帧间隔太长，或者录像机卡住了。调小相机的关键帧（I 帧）间隔，或调大 `timeout_seconds`。

### 测试相机地址

```text
sky-monitor analyze "rtsp://viewer:PASSWORD@192.168.1.64:554/Streaming/Channels/101" --out test.jpg
```

这条命令在监测程序之外读取这个地址：查看两次，间隔 15 秒。它以 JSON 打印测得的结果，并把标注后的画面写到 `test.jpg`（这个文件不能已经存在）。地址出错时，它打印的代码和信息与监测程序显示的一样，比如 `sky-monitor: NO_FRAMES: ... method SETUP failed: 500 Internal Server Error`。

- 地址按原样使用：`${NAME}` 只在设置文件中替换。在 Windows 命令提示符中，`%SKY_CAMERA_PASSWORD%` 会替换成环境变量的值；在 PowerShell 中写 `$env:SKY_CAMERA_PASSWORD`。
- 白天只有画面本身有参考价值；判定需要夜空。
- `analyze` 也能读取图片或录像：选定阈值之前，拿晴夜和多云夜晚的录像试一试。

在设置页上，“试拍一张”几秒钟就能做一次简短的测试：视频流在 4 秒内取 8 帧，snapshot 和 file 相机取一张画面；画面按 1280 像素宽显示，标出其中找到的点源（视频流要求前后两半都找到），并数出其中有多少落在天空范围内。对设置文件里已有的相机，它会用文件里存的用户名、密码和选项。失败时，它显示代码和提示，比如“相机或录像机不接受这个用户名或密码。”或“Sky Monitor 读不到这个环境变量……”。点源还不等于星：哪些随天空移动，只有运行中的监测程序才能分辨。

### STALE：画面卡住

`the picture has not changed for N s`：相机发来完全相同的画面，持续时间超过了 `stale_after_seconds`（300 秒）。卡住的画面看起来就像一片平静的天空，所以按“无数据”处理。

- 相机或录像机一直重复发送最后一帧：重启它。
- 全天相机软件不再写出图片（`file`、`snapshot`）：重启这个软件。如果它本来就超过 5 分钟才写一次，把 `stale_after_seconds` 调到比它的周期更长，并看下一节。
- 只有完全相同的画面才会被发现：画面卡住、但叠加的时间戳还在走，算作有变化。

### snapshot 和 file 相机

- `UNREACHABLE`：地址不对，或者相机关着。监测程序总是直接连接相机，从不经过系统代理。
- `HTTP_401`：设置 `username` 和 `password`；`HTTP_404`：路径不对。
- `NOT_A_SNAPSHOT`：这个地址给出的是视频流（MJPEG）；请用 `type = "stream"`。
- `DECODE`：地址返回的是网页或错误文字，而不是图片：在浏览器里打开看看。
- `UNREADABLE`、`NO_FILES`：路径不对；文件夹里没有 `.jpg`、`.png`、`.bmp`、`.tif` 或 `.webp` 图片；或者写图片的程序锁住了文件。
- 一直是 `CONFIRMING`：图片的更新间隔超过 5 分钟（max(4 × `interval_seconds`, 300 秒)），任何星点都无法确认。让全天相机软件更频繁地写出图片。

### NO_FFMPEG

安装版自带 ffmpeg。从源码运行时，安装 `ffmpeg` 附加组件（`python -m pip install ".[ffmpeg,tray]"`），把 ffmpeg 加到 `PATH`，或者直接指定：`ffmpeg = "C:/tools/ffmpeg.exe"`（用正斜杠）。

### ANALYSIS_ERROR

是分析出错，不是相机的问题。日志里有 `camera <name>: the analysis failed` 和一段 traceback；报告问题时附上这几行，如果可以，再附上这台相机的预览图或一张存档帧。

## 看起来不对的判定

先打开预览图（在状态页上，或 `preview/<camera>.jpg`）：绿圈是计入的星，紫色是未确认的光源，黄色方框是固定亮点；格子有星为绿色，无星为红色，被亮光淹没为灰色。

### TOO_BRIGHT，以及天黑了却显示 DAYLIGHT

*画面过亮*：一半以上的天空被亮光淹没，也就是亮于满量程的 85%，或者在月亮附近亮于天空背景中位数的三倍。

- 暮光或白天，相机开着自动曝光：正常。
- 相机自带的红外灯照亮了它的防护罩、墙或雾：关掉红外灯，让相机保持夜间（黑白）模式。
- 天空区域里有灯、亮着的窗户或月亮：用 `exclude` 把它排除，并检查灰色的格子。

天已经黑了，却显示 *天还没黑：太阳高度 ……*：

- 站点经度的正负号写反了：东经为正，中国的站点经度是正数。
- 电脑的时钟或时区不对：监测程序用的是电脑的时间。`sky-monitor doctor` 会打印此刻的太阳高度；拿它和星图软件对比。

### 长时间显示“正在准备”

- `CONFIRMING` 在启动后只持续一次查看。如果一直这样，见上文 snapshot 和 file 相机的更新间隔。
- `WARMING_UP` 在第一次启动后、画面尺寸变化后，或删除了学到的状态之后，持续约 15 分钟。固定亮点保存在磁盘上，所以以后的重启会跳过这一步。

### 晴空被判为多云或部分有云

- **检测到的光源本来就很少**：用了低码率的子码流，或者压缩太重。码率不足的视频流最先丢掉的就是星点；请读取主码流，并给足码率。
- **边缘一圈红色格子**：天空区域包含了树、屋顶、地面或叠加的文字，那里永远看不到星，覆盖率因此一直偏低。在设置页上画出天空范围和忽略框，或者设置 `rectangle`、`circle`、`exclude` 或 `mask`。
- **大量紫色标记**：星在两次看到之间移动的距离超过了允许值，镜头视场窄时常见。调大 `drift_px_per_minute`：至少为 0.25 × 画面宽度（像素）÷ 水平视场（度）（见[设置参考（英文）](configuration.md)）。
- **星被标成黄色方框**：天极附近的星几乎不动，可能被学成固定亮点。窄视场的画面里不要包含天极，或者接受少掉的这几颗星。
- **覆盖率够，星不够**（`status.json` 中 `requiredStars` 大于 `starCount`）：这台相机在晴夜也看不到 50 颗星。在晴朗无月的夜晚、监测程序运行时，执行 `sky-monitor calibrate`：它保存最近 30 分钟星数的中位数，此后晴空只需达到它的一半。星数的波动超过中位数的一半时，这条命令会拒绝（`--force` 可强制接受）；月亮在地平线以上时，它会给出提醒。也可以调低 `min_stars`。
- **镜头上有露水、霜或灰尘**：会被判为有云，这是应该的：相机同样看不到星。

### 晴夜却判为 THIN_CLOUD

*有薄云：星光只有晴夜的 x%*。相机把看到的星，和它在同一恒星时、最晴朗的几个夜晚学到的星数相比（见[怎样判断](how-it-works.zh-CN.md)）。

- **基准还很新**：某一刻钟只有两三个其他夜晚见过时，由其中最好的一晚定下标准；如果那一晚特别通透，标准就会偏高。有四个夜晚以后改用第二好的；随着夜晚增多，它会稳定下来。
- **暮光**：暮光的修正是在一台相机上测出来的；另一台相机在太阳 -15° 到 -11° 之间丢星的方式可能不同。
- **画面里有月亮**：它的光晕会被排除，但藏在光晕里的星仍然计入预期。
- **相机或视野变了**：地址、类型、`frames`、`seconds`、`max_width` 或天空区域变了，基准会自己重新开始，日志里写着 `its picture changed; the clear-night reference starts again`。监测程序看不出的变化，比如在相机上改了曝光、增益或码率，重新对焦，或者相机挪动了，基准仍是原来的，要很多个夜晚才能适应。给这台相机起一个新的 `name`：它的基准、固定亮点和校准都会重新开始。
- **对你的天空太严格**：`cloud_tolerance = "lenient"`（55% / 30%），或者在 `[analysis]` 下调低 `clear_transparency` 和 `cloudy_transparency`（最低到 0.2 和 0.05）。

**完全没有通透度**：状态页显示“*n* 颗星 (需要 *m*)”，而不是“星数为晴夜的 *x*%”。原因是基准还不知道这一刻钟（要有两个其他夜晚在完全天黑、月亮落下时看过它），或者这里预期的星不到 60 颗，或者没有填站点经度。在那之前，薄云只能靠最低星数来判断。

### 天空晴朗，顶却不开

消息显示 *已观察 x/10 分钟，平均 y% 的天区有星（达到 70% 即允许开顶）*。这里的 y 是等待期内天空质量的平均值：即覆盖率，在有薄云、或星数不到最低星数的 1.6 倍时会被拉低（见[怎样判断](how-it-works.zh-CN.md#5-一台相机的判定)）。

- **y 一直低于 70**：按这台相机的格子来看，天空部分有云、星太少，或者有薄云；见上面几节，或者设置 `cloud_tolerance = "lenient"`。
- **x 一再回到 0**：多云的查看、低于 40% 的查看，或者没有判定的查看，都会让等待重新开始。一台每隔几次查看就失败一次（偶尔超时）的相机，每次都会让等待重来：在 `history/` 或状态页的今夜走势图里找中断。
- **“预报 …… 小时内有雨”**：降雨否决（`rain_veto_hours`）在预报有雨时让顶保持关闭。
- **太阳**：开顶要等太阳低于 -8°（`sun_max_altitude_deg`），拍摄要等到 -12°。

## 预报

状态页的来源表为每个来源列出它最后一次回答的时间（超过三个小时会标为 *已过期*）以及它的错误：

- `cannot reach the server: ...`：没有网络、域名解析失败、防火墙，或者代理。设置了却已失效的系统代理（Windows 上 VPN 工具或游戏加速器留下的）会被自动绕过；能连上但返回错误的代理则不会。在 Windows 的代理设置里关掉它，或者修好它。
- `no answer within 20 s`：网络慢或拥堵。
- `HTTP 401` / `HTTP 403` 之类：服务拒绝了密钥、密钥所属的套餐，或者（和风天气）API Host：把 `qweather_host` 设成你账户的 API Host。
- `QWeather answered code N`、`Caiyun answered status ...`：服务自己的错误，通常与密钥或套餐有关。

状态页上没有预报这一块：站点的 `latitude` 和 `longitude` 没有填，或者设置了 `[forecast] enabled = false`。显示 *暂无今夜的预报。*：还没有来源回答今夜这几个小时，比如刚启动的时候。彩云天气和和风天气既要把名字写进 `providers`，也要有密钥。每小时向各来源请求一次；如果某一轮没有任何来源回答，十分钟后再试。`sky-monitor forecast --refresh` 立即请求，并打印每个来源的用时和错误。

## 视宁度记录

状态页的“视宁度”卡片会写明最近一张为什么没测出：*最近一张 <时间>：没测出（<错误>）*。

- `below the optics' floor`：星点并不比望远镜自身的模糊更宽，这是不可能的。要么底片比例尺不对（取自帧的 WCS，或文件头里的 `FOCALLEN` 和 `XPIXSZ`），要么 `[seeing] optics_arcsec` 设得太大。
- `no plate scale`：文件头里既没有 WCS，也没有 `FOCALLEN` 和 `XPIXSZ`。
- `too few stars`：能测的星不到 20 颗。测出的帧还要有 `[seeing] min_stars` 颗星，才计入当晚。
- `timeout`：这一帧测了 5 分钟还没有测完。
- `unreadable`：连续三次都读不了这一帧。

显示 *今晚还没有测到 light。*：`[seeing] images` 指向的文件夹不存在（默认是 `Documents/N.I.N.A`），或者那些帧不是 light。监测程序启动时已经超过十二小时的帧不会去测；要测它们，用 `sky-monitor seeing --backfill <文件夹>`。

## 收不到提醒

可以开顶时（不是可以拍摄时）发出提醒，每 30 分钟重复一次，直到点了 *已读* 或 *已开顶*；天空不再满足条件时，最后发一条“天空不再满足开顶条件”。顶一旦标记为已开顶，这些提醒就停止；`enabled` 为 false 的渠道什么都不发。

用状态页或设置页上的 *发送测试提醒*，或者 `sky-monitor test-email` 和 `sky-monitor test-push`，测试每个已开启的渠道。测试用的是正在生效的设置：先保存；新设置还在等待生效时（见下文），测试仍用之前的设置。状态页显示 *最近邮件* 和 *最近微信推送* 及其错误；日志里有 `mail not sent (...)` 和 `push not sent (...)`。

**相机提醒**（`[reminders] on_camera_lost`）。天黑后、当晚没有暂停监测时，一台相机 30 分钟没有可用的画面，就提醒一次（*相机 <名称> 没有画面*），恢复时再提醒一次。计入的是没有画面、读不了画面或画面卡住（`NO_FRAMES`、`TIMEOUT`、`STALE`、`NO_FFMPEG`、`BAD_URL`、`NOT_A_SNAPSHOT`、`TOO_LARGE`、`DECODE`、`UNREADABLE`、`NO_FILES`），以及 `ANALYSIS_ERROR`。连不上的 snapshot 相机（`UNREACHABLE`）或返回 HTTP 错误的（`HTTP_<code>`）不会提醒：这两种请留意状态页。

**邮件。**

- `the mail server refused the user name or password`：QQ、163 等大多数国内邮箱要用 SMTP 授权码，而不是邮箱密码；授权码在邮箱网页版的设置里开启 SMTP 后生成。用户名是完整的邮箱地址。
- 立刻出现 SSL 或连接错误：`port` 和 `security` 不匹配。465 配 `"ssl"`，587 配 `"starttls"`。
- 发件人被拒：很多邮箱只接受登录账户本身作为发件人；`from` 留空，或者设成同一个地址。
- 超时：网络封锁了发信端口。
- 测试邮件能收到，提醒却收不到：看看垃圾邮件文件夹，并检查 `[reminders]`。

**微信推送。**

- `WxPusher refused it: ...`：令牌不对或已失效。重新扫码，在设置页的“微信推送”里，或者用状态页上的 *设置微信推送*，粘贴新的令牌（以 `SPT_` 开头）。
- `Server酱 refused it: ...`：检查 SendKey。
- `cannot reach the service: ...`：工控机连不上互联网。
- `no push token is set`：同样的方法设置一个令牌。

## 状态页

### 其他电脑打不开

- 必须打开共享：在设置页上打开“共享”并保存，或者设置 `[web] share = "lan"`。否则其他电脑只会看到 *this page is for the observatory computer only*（此页只供工控机使用）。
- 用工控机自己的状态页上显示的地址（比如 `http://192.168.1.20:11112/`），而不是 `127.0.0.1`：后者永远指你面前的这台电脑。
- 工控机上的 Windows 防火墙必须在专用网络上放行监测程序：第一次启动时 Windows 询问，就允许；或者为 TCP 端口 11112 添加一条入站规则。网络被设为公用网络时，Windows 更严格；把天文台的网络设为专用网络。
- 页面能打开，按钮却不能用：按钮需要控制口令。显示 *未设置控制口令，按钮只能在工控机上使用* 时，在工控机上设一个：设置页上的“控制口令”，或者状态页上的 *设置控制口令*。连续输错五次，那台电脑会被锁定十分钟。
- 在其他电脑上看不到“设置”，直接打开它的地址会得到 *settings are changed on the observatory computer*（设置只能在工控机上修改）：设置只能在工控机上改。
- 从外网访问天文台，请通过私有网络（VPN）；状态页是普通的 HTTP。

### 哪里都打不开

监测程序没有运行；设置了 `[alpaca] enabled = false`（状态页也随之取消）；或者 `port` 不是 11112。如果 `[alpaca] host` 填的是这台电脑自己的网络地址，服务器只在那个地址上监听，工控机自己的浏览器也会被当成另一台电脑；请改用 `"0.0.0.0"`。

显示 *open the page as http://127.0.0.1*（请用 http://127.0.0.1 打开）：工控机上的浏览器用了你自己设的、指向 `127.0.0.1` 的名称访问，比如写在 hosts 文件里的名称。请用 `http://127.0.0.1:11112/` 或 `http://localhost:11112/` 打开：状态页拒绝其他名称，免得别处的网页借一个自己的名称访问到它。

### “结果已过期”

- **夜里**：监测程序停止了（它最后的结果 `STOPPED` 立即过期）或卡住了，电脑休眠了，或者所有相机查看一遍要超过 3 分钟（有几台慢的相机）。检查托盘图标和日志。白天以及监测程序空闲时，每个结果有效 15 分钟，比两次查看之间的 5 分钟长。
- **只在另一台电脑上**：状态页拿那台电脑的时钟和 `validUntil` 比较。那台电脑的时钟快了几分钟，就会显示已过期；让两台电脑都从网络同步时间。

## 设置保存不了或没有生效

设置页只在结果是有效设置时才写入文件；否则显示 *没有保存：* 和原因，文件保持原样。

- *没有保存：camera: the list does not match the settings file; reload the page*：打开设置页之后，文件里的相机被改过，可能是手动改的，也可能是在另一个标签页里改的。刷新页面，再改一次。
- *没有保存：* 后面跟着一条设置错误信息，和[设置错误](#设置错误)里的一样：这次修改，或者文件里原有的内容，不是有效的设置。程序读不到的 `${NAME}` 也会让保存失败。
- *没有保存：... Access is denied*（Windows）：另一个程序占用着设置文件，比如编辑器、同步工具或杀毒软件。关掉它，再保存一次。
- *读不出设置*：文件有错误，通常是手动修改造成的；下面的信息指出了错误。改好文件，再点 *重试*。
- *新设置已保存，正等屋顶的判定为“关闭”后生效：有软件正在读取安全设备。*（状态页上显示 *新设置已保存，等屋顶的判定为“关闭”后生效……*）：N.I.N.A. 之类的软件连接着安全设备，屋顶可能开着。重新开始会让设备报告不安全，所以新设置要等判定为“关闭”（见 [N.I.N.A.](nina.zh-CN.md#nina-连接期间保存设置)）。
- *Sky Monitor 没有重新启动起来*：保存后一分钟内，监测程序没有应答。可能是重新开始失败了，比如改动“共享”后没能重新占到端口，程序随之退出；也可能是手动改了端口或 `host`，监测程序现在在别的地址应答。查看数据文件夹里的 `sky-monitor.log`，再重新启动程序。

## 安全设备报告不安全

见 [N.I.N.A. 和其他 ASCOM 软件](nina.zh-CN.md)。简单地说，设备在以下情况报告不安全：

- 还没有软件连接时，以及每次重启程序之后：在 N.I.N.A. 中重新连接。在设置页保存不会断开连接；
- 结果过期时（见上文）；
- 监测程序启动后、或在设置页保存后重新开始时，至少十分钟；以及在没有软件连接时标记了 *已开顶* 之后；
- 设备 1 还包括：太阳低于 -12° 之前；任何一次查看不是 `CLEAR` 时；`imaging_moon_max_illumination` 小于 1、且照亮比例超过它的月亮在地平线以上时；
- 从另一台电脑访问时，除非设置了 `[alpaca] host = "0.0.0.0"`：*the safety devices serve this computer only*。

软件连不上、并得到 *connect through 127.0.0.1 or localhost* 时，说明它用别的名称访问设备：请用 `127.0.0.1` 或 `localhost`（见[连接 N.I.N.A.](nina.zh-CN.md#连接-nina)）。

## 标记 *已开顶* 后监测没有暂停

有软件连接着安全设备时，*已开顶* 只结束提醒：暂停的监测程序会报告不安全，那个软件就会关顶。设置 `[operator] pause_when_opened = false` 时，这个标记从不暂停监测。
