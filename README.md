# KRKRSDL3 构建与测试

此仓库提供 [KRKRSDL3 核心](https://github.com/RichardGuan1/krkrsdl3) 的 CMake 工程、依赖清单、平台入口和运行时测试。初次编译请从这里克隆完整工程。

## 获取源码

```sh
git clone --recurse-submodules https://github.com/RichardGuan1/krkrsdl3_build.git
cd krkrsdl3_build
git submodule status --recursive
cmake -P tests/check_sources.cmake
```

`cpp` 行以空格开头表示版本匹配。最后一条命令需要 CMake 3.28+，会检查七个平台的源清单，其中 Windows 分别检查启用和关闭 FFmpeg 的配置。

试用开发版时，在克隆命令中加入 `--branch develop`。已有检出在切换分支或更新后执行以下命令，确保核心来源和版本与当前构建提交一致。若修改过 `cpp`，先保存本地工作。

```sh
git submodule sync --recursive
git submodule update --init --recursive
```

## Windows x64 快速开始

安装 Git、Visual Studio 的「使用 C++ 的桌面开发」工作负载和 Windows SDK。根据编译器选择 CMake 版本。

| Visual Studio | CMake | 脚本参数 | 输出目录 |
| --- | --- | --- | --- |
| 2026 | 4.2+ | `2026` | `out/windows-msvc-2026/Release` |
| 2022 | 3.28+ | `2022` | `out/windows-msvc/Release` |

在仓库根目录的 PowerShell 中运行。以下以 VS 2026 为例。

```powershell
./script/prepare-vcpkg.ps1
./script/build-windows-msvc.bat 2026
```

首次运行需要联网下载工具和依赖，FFmpeg 编译耗时较长。准备脚本按 [vcpkg.json](vcpkg.json) 中的 `builtin-baseline` 在 `out/` 检出 vcpkg，只在当前会话设置 `VCPKG_ROOT`。换一个 PowerShell 窗口后可重跑准备脚本。更换工具链时使用新的构建目录。

### 验证运行时

安装 Python 3.10+。下列命令使用自带场景，无需另行下载游戏。第一条测试插件加载和静态画面点击，第二条测试影片、图层、窗口、存读档和磁盘音频。

```powershell
$exe = "out/windows-msvc-2026/Release/krkrsdl3.exe"
python -B tests/smoke.py --exe $exe
python -B tests/regression.py --exe $exe --disk-audio
```

VS 2022 请改用表中的输出目录。测试报告位于 `out/regression-*/`。OpenGL、Vulkan、系统播放器和 H.264/AAC 长片测试的条件见[离屏测试说明](tests/autotest.md)。

### 分步构建与 BPG 检查

在已准备好 vcpkg 的 PowerShell 中执行。VS 2022 的预设名去掉末尾的 ` 2026`。

```powershell
cmake --preset "Windows Config MSVC 2026"
cmake --build --preset "Windows Debug Build MSVC 2026"
cmake --build --preset "Windows Release Build MSVC 2026"
cmake --build --preset "Windows Debug Build MSVC 2026" --target check_bpg
cmake --build --preset "Windows Release Build MSVC 2026" --target check_bpg
```

## 平台与构建入口

目前完整编译和离屏回归已在 Windows x64、VS 2026 上验证。其余平台列出构建入口，源清单通过不代表已在目标设备上运行。

| 平台 | 入口 | 主要工具 |
| --- | --- | --- |
| Windows | [MSVC](script/build-windows-msvc.bat) · [LLVM-MinGW](script/build-windows.bat) | Visual Studio 或 LLVM-MinGW |
| Linux | [build-linux.sh](script/build-linux.sh) | GCC、Ninja |
| Android | [Android 工程](android) | Android SDK、NDK |
| macOS | [build-macos.sh](script/build-macos.sh) | Xcode 或 Command Line Tools |
| iOS | [build-ios.sh](script/build-ios.sh) | Xcode、iOS SDK |
| WebAssembly | [build-emscripten.bat](script/build-emscripten.bat) | Emscripten SDK |
| OpenHarmony | [OHOS 工程](ohos) | DevEco Studio |

[构建预设](CMakePresets.json)和[源文件清单](cmake)决定参与构建的模块。常用开关包括 `USE_FFMPEG`、`USE_RENDER_GL`、`USE_RENDER_VK` 和 `ENABLE_AUTOTEST`，可用性取决于目标平台。

## 文档和反馈

[图层](docs/layer-system.md) · [渲染](docs/rendering.md) · [窗口](docs/window-system.md) · [E-mote](docs/emoteplayer-analysis.md)

构建问题请到[核心仓库提交](https://github.com/RichardGuan1/krkrsdl3/issues/new/choose)。附上 `git rev-parse HEAD`、`git -C cpp rev-parse HEAD`、工具链版本、构建命令和第一条错误信息。删除日志中的个人信息。

分发前请阅读 [LICENSE](LICENSE)、[核心许可](https://github.com/RichardGuan1/krkrsdl3/blob/main/LICENSE) 和第三方库许可。
