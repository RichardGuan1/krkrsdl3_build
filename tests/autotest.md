# 离屏自动化测试宿主（autotest）

给「不开窗口、不出声，按帧推进，随时截图，能点能打字，还能跑脚本」这套验证流程用的宿主模式。
自研取向：**无常驻服务、无网络**，一次跑一趟旅程，产物落成 PNG + 文本报告，
要改判据就改脚本再跑一遍。

- 引擎侧：`cpp/environ/PlatformAutoTest.h` + `cpp/environ/sdl3/sdl3_autotest.cpp`（SDL3 主循环与送显钩子）
- 脚本侧：`cpp/plugins/autotest.cpp`（ncbind 模块 `autotest.dll`，暴露全局 `AutoTest`）
- 启动器与示例旅程：`tests/run.py`、`tests/harness_boot.tjs`、`tests/harness_click.tjs`（本文档同目录）

## 运行时回归

在构建仓库根目录执行，替换实际可执行文件路径。需要 Python 3 和开启 ENABLE_AUTOTEST 的 SDL3 构建。默认影片测试使用支持 AVI、原始视频和 PCM 的 FFmpeg。

```sh
python -B tests/smoke.py --exe out/full/Release/krkrsdl3.exe
python -B tests/regression.py --exe out/full/Release/krkrsdl3.exe --disk-audio
```

第一条检查插件注册、正常解析与静态画面点击。第二条使用软件渲染和 SDL 虚拟窗口，生成自制短片、资源和独立存档。在 `out/regression-*` 中检查每个进程的 `runner.log`、`console.log`、`state.txt` 及截图。脚本缺少完成标记、进程非零退出或超时均判失败。常规用例限时 20 秒，两分钟影片限时 130 秒。

- 影片覆盖 I420、BGR24、PCM、损坏输入、暂停恢复、定位、片尾、重开与中途关闭。
- Windows 的 `USE_FFMPEG=OFF` 程序使用 `--media-foundation`。保留有声和无声 NV12，另测 I420 底部色条和 BGR24 的行填充、上下方向与通道顺序。损坏输入在系统后端应由空图层播放器结束，FFmpeg 应拒绝打开。两者随后都要重新打开正常影片。参数只选择测试场景，后端由编译选项决定。
- 可选的 `--disk-audio` 另跑一次连续播放，要求 SDL disk 输出 S16LE 双声道 44100 Hz。检查四次白条与四次音频脉冲各自相对首个事件的时间，目标间隔 500 ms，允许偏差 100 ms。此项无法测量扬声器和显示器之间的绝对延迟。没有该驱动时可省略此参数。
- 在具有显示驱动的机器上追加 `--gpu`，用 OpenGL 和 Vulkan 分别复测取景、混合、缩放和点击。窗口仍离屏，运行时检查初始化日志及软件回退。两种后端都必须可用。
- 画面与输入覆盖转场中间帧、两个主图层的取景与混合、缩放和全屏状态切换、模拟 ZoomView 回调、点击及关闭次窗口。实际 DPI 和移动端触摸需单独验证。
- 脚本与存储覆盖 KAG 错误行、目录枚举、PBD、LZ4、最小 PSB v4、同槽位隔离、嵌入与外置缩略图。读档时颠倒两个目录的顺序，并校验文件时间和摘要。

### 可选的 H.264/AAC 回归

提供带 libx264 和 AAC 编码器的 FFmpeg 命令行程序即可生成 MP4 测试片。播放端需支持 MP4、H.264 和 AAC。命令行程序只用于制片，常规回归无需安装它。

```sh
python -B tests/regression.py --exe out/full/Release/krkrsdl3.exe --ffmpeg ffmpeg --disk-audio --soak
```

系统播放器构建仍需追加 `--media-foundation`。只加 `--ffmpeg ffmpeg` 时测试两秒短片的播放、暂停和跳转。样片为 20 fps，关键帧间隔 40 帧，跳到 1100 ms 后位置和画面都应前进。

加上 `--disk-audio` 后检查完整短片的四次闪光和四次提示音。从 1200 ms 开始播放时，只应保留 1500 ms 的一组提示。每段音频脉冲至少需要 220 个左声道采样的绝对值超过 1000，以排除 AAC 尾部的短暂振铃。

FFmpeg 播放器还会检查 4 秒、10 fps 的 `mp4-tail`。低帧率会延长片尾视频帧等待展示的时间，期间仍应连续输出音频。八次提示须全部出现，末次也要满足 100 ms 的节奏偏差上限。

`--soak` 需要同时指定 `--ffmpeg` 和 `--disk-audio`。它追加两分钟连续播放，要求闪光和提示音各 240 次，分别沿用相对首次提示的 100 ms 偏差上限。

---

## 0. 编译开关

整块能力由根 `CMakeLists.txt` 的 `option(ENABLE_AUTOTEST ... ON)` 控制，可以整块摘掉：

```
cmake -D ENABLE_AUTOTEST=OFF out/windows && cmake --build out/windows --config Release   # 发布构建：摘掉测试宿主
cmake -D ENABLE_AUTOTEST=ON  out/windows && cmake --build out/windows --config Release   # 日常/测试构建（默认）
```

（宏是全局 `add_definitions`，所以来回切换会触发整棵工程重新编译；源文件数 304 ↔ 302。）

关闭时的效果：
- `sdl3_autotest.cpp`、`plugins/autotest.cpp` 不进源文件列表（`cmake/cmake_environ.txt`、
  `cmake/cmake_plugins.txt`），`autotest.dll` 模块不注册，`AutoTest` 全局不存在；
- 宏 `_KRKRSDL3_AUTOTEST` 不定义，`PlatformAutoTest.h` 里的声明换成同名 `inline` 空实现，
  所以 `sdl3_app.cpp` / `TVPWindow.cpp` 的调用点不需要各自的 `#ifdef`，编译期就被折成常量
  （`nm` 查产物里 `TVPAutoTest*` 符号数量为 0，实测已验证）；
- `-offscreen` / `-silent` / `-frames` / `-dump` / `-at_harness` 变成无人读取的普通命令行项，
  游戏照原样启动。

---

## 1. 命令行开关

| 开关 | 作用 |
|---|---|
| `-offscreen` | 窗口带 `SDL_WINDOW_HIDDEN` 创建且始终不显示；同时**不**隐藏控制台，stdout 可以继续收日志 |
| `-silent` | 在 `SDL_Init` 前把 `SDL_AUDIO_DRIVER` 设成 `dummy`：音频链路照常走，声音不落地 |
| `-frames=N` | 呈现满 N 帧就收尾退出（脚本卡住时的硬上限） |
| `-dump=PATH` | 退出前把最后一帧写成图片（扩展名 `png` / `bmp`） |
| `-at_harness=PATH` | 游戏**正常启动之后**再执行这个本地 TJS 脚本，由它接管后续流程 |

既有的 `-render=software` / `-window=WxH` / `-vsync=0` / `-stretch=1` 都照常可用；
离屏跑建议 `-render=software -vsync=0`（最快最稳，且三种后端都能截图，各后端回读方式见 §5）。

完全无显示环境再加 `SDL_VIDEODRIVER=dummy`（`run.py --dummy`），已实测截图照样有效。

不带任何上述开关时，主循环与送显路径各自只剩一个恒假的 `TVPAutoTestActive()` 分支，
除此之外没有任何残留（`autotest.dll` 也不加载）；想连这个分支都不要，按 §0 用 `ENABLE_AUTOTEST=OFF` 重新配置——
`TVPAutoTestActive()` 在关闭的构建里是 `inline` 常量 false，整个块编译期就折没了。

## 2. AutoTest 脚本 API

宿主脚本第一行先 `Plugins.link("autotest.dll");`，之后全局 `AutoTest` 可用。
坐标一律是**窗口像素坐标**（和真实鼠标事件同一解释路径，letterbox 偏移与缩放由引擎换算）。

| 调用 | 含义 |
|---|---|
| `AutoTest.capture(path)` | 预约抓取 → 跑一帧 → 写成 png/bmp。刚注入的输入会算进这一帧 |
| `AutoTest.pump(n)` | 立即跑 n 个完整帧，返回实际跑过的帧数 |
| `AutoTest.frame()` | 已呈现帧数 |
| `AutoTest.checksum()` / `brightness()` | 最近一次 capture 那帧的 RGB 指纹（16 位十六进制）与平均亮度 0-255 |
| `AutoTest.size()` / `title()` / `offscreen()` | 窗口尺寸串、窗口标题、是否离屏 |
| `AutoTest.click(x, y)` / `rightClick` / `doubleClick` | 移动 + 按下 + 空跑两帧 + 松开，节奏与真人点击一致 |
| `AutoTest.moveTo(x, y)` / `mouseDown` / `mouseUp` / `wheel(x, y, dx, dy)` | 拆开用的原子输入 |
| `AutoTest.tapKey(name, hold)` / `keyDown(name)` / `keyUp(name)` | 按键，`name` 用 SDL 扫描码名（`RETURN` `ESCAPE` `SPACE` `LEFT` `A` `F1` …） |
| `AutoTest.type(text)` | 文本输入（走引擎的 IME 提交路径，可输中文） |
| `AutoTest.log(n)` | 引擎日志最后 n 行 |
| `AutoTest.write(path, text)` | 把文本写进本地文件（自己的报告/断言结果） |
| `AutoTest.lastError()` | 最近一次注入/导出的失败原因 |
| `AutoTest.quit()` | 结束进程 |

TJS2 字面量提醒：数组是 `[a, b]`（`.add()` / `.length`），字典是 `%[k: v]`——`%[...]` 不是数组。

## 3. run.py 启动器

```
TESTGAME=/path/to/testgame        # 换成你的测试游戏目录
python tests/run.py --game "$TESTGAME/data.xp3" \
    --harness tests/harness_boot.tjs --frames 2400 --every 400
python tests/run.py --game "$TESTGAME/data.xp3" \
    --harness tests/harness_click.tjs --click 90,310 --key ESCAPE --arg at_settle=90 --dummy
```

常用项：`--game`（默认 `out/testgame/data.xp3`，仓库里通常不存在，请用 `--game`
显式指定测试游戏，如 `"$TESTGAME/data.xp3"`）、`--harness`、`--out`（默认 `out/autotest/<时间戳>`）、
`--frames`、`--every`、`--click X,Y`（可重复）、`--key NAME`（可重复）、`--type 文本`、
`--arg K=V`（任意自定义旋钮，转成 `-K=V`）、`--window WxH`、`--renderer`、`--visible`、`--dummy`、
`--dump-last`、`--dry-run`。

跑完打印 `exit=`、产物 PNG 列表、`state.txt` 内容和 console.log 末尾。

## 4. 示例旅程

在仓库根目录执行以下检查。第一条只需 CMake 和已检出的 cpp，第二条需要开启 AutoTest 的 SDL 构建和 Python 3.10 以上版本。

```sh
cmake -P tests/check_sources.cmake
python tests/smoke.py --exe out/windows/Release/krkrsdl3.exe
```

清单检查覆盖七个平台的常用开关组合，不能代替目标平台的编译和运行。
冒烟测试使用自带的小场景，验证内置插件、点击回调和前后画面指纹。任一检查未通过时返回非零退出码。
为保留静态场景首次送显的画面，run.py 对自带的交互脚本自动启用 `-dump`，会额外生成 last.png。
直接启动引擎时请显式传入 `-dump=路径`。持续回读会影响性能，其他自定义宿主仍自行选择。

- `tests/harness_boot.tjs`：按 `-at_frames` 推进，每 `-at_every` 帧存一张 `boot_<帧号>.png`，
  再把帧号 / 标题 / 指纹 / 亮度逐帧记进 `state.txt`。用来看启动过程在哪一帧变成什么。
- `tests/harness_click.tjs`：稳定 `-at_frames` 帧后，依次注入 `-at_clicks` / `-at_keys` /
  `-at_type`，每步前后各截一图，`state.txt` 里给出 `changed=0/1` 与前后指纹——这一步到底有没有生效。
- `tests/harness_perf.tjs`：预热 `-at_every` 帧后用 `System.getTickCount()` 测
  `-at_frames` 帧墙钟时间，写出 `perf.txt`（`fps` / `msPerFrame`）。用于渲染后端
  性能对比；须用真正绑定 DrawDeviceD3D 的游戏（如 `<测试游戏目录>/data.xp3`），
  否则只走软件 RenderManager 看不出后端差异。详见 `docs/rendering.md` §8。

迭代方式：先跑 boot 找到目标画面 → 看图定坐标 → 用 click 旅程带坐标重跑 → 看 `changed` 与前后两图。

## 5. 已知边界

1. **三种后端都能截屏，只有一条取帧通路**：预约后在 `TVPWindow::PresentTexture` 里经渲染后端的
   `LockTexture` 拿像素（接口约定 RGBA、自上而下行序）。软渲染是 CPU 缓冲零拷贝；OpenGL 复用
   `LockTarget` 的目标回读（一般贴图则挂临时 FBO 读）；Vulkan 复用 image→staging 拷贝
   （一般贴图本身就是 host-visible 线性图像，直接给指针）。截图语义是**首窗口送显的合成内容帧**，
   不含 letterbox 黑边与次级窗口；窗口实际尺寸看 `AutoTest.size()`。
2. 抓帧是**按需**的：只有预约（`capture()`）后的那次送显才取像素；主循环与 `TVPWindow::PresentTexture`
   各自只留一个 `TVPAutoTestActive()` 分支，普通进游戏恒假、OFF 构建整块折掉。
   软渲染拿到的是合成缓冲的零拷贝指针，实测 1280x720 约 40 fps（早期"每帧回读渲染目标"的写法只有 15-18 fps）。
   `-dump` 例外：它要的就是最后一帧，所以持续保留最新送显帧。
   `checksum()` / `brightness()` 描述的是最近一次抓到的帧，不是"当前"帧。
3. `pump()` 从脚本里嵌套驱动主循环（与模态窗口 `TVPDrawSceneOnce` 同一条路径），
   所以脚本可以同步地"等 N 帧"；引擎计时器仍按墙钟推进，长旅程建议直接多跑帧而不是 sleep。
4. 要更快迭代可以 `--window 640x360`（注意点击坐标随之减半）。
5. `AutoTest.write` 走引擎文本流，落盘是 UTF-16LE（`run.py` 已按 BOM 自动识别）。
6. 测试宿主只在 SDL3、非 OHOS 且 `ENABLE_AUTOTEST=ON` 的构建里编译（§0；
   `cmake/cmake_environ.txt`、`cmake/cmake_plugins.txt`、`_KRKRSDL3_AUTOTEST` 宏）。
   OHOS 等非 SDL3 环境里，核心侧的调用点由头文件的 `inline` 空实现接住，不需要额外条件编译。
7. `-render=vulkan` 的退出崩溃（原 0xC0000374 堆损坏）已修复：三个后端正常退出 `exit=0`。
   若再次出现非 0 退出码，先查是否有新增的重复释放（Target 的采样包装、mesh 资源）。
