# KRKRSDL3 构建与测试

> [!IMPORTANT]
> 构建系统和测试已并入 [FishyWorks/krkrsdl3](https://github.com/FishyWorks/krkrsdl3)。本仓库停止维护，仅供复测旧版本。
>
> 请按[主仓构建说明](https://github.com/FishyWorks/krkrsdl3#readme)克隆和编译当前版本，无需初始化子模块。迁移前请保存本仓库和 `cpp/` 下的本地修改，再将主仓克隆到新目录。

## 复测旧版本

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

### 可选的 Theora 视频解码器

默认由 FFmpeg 解码 Theora。若要优先使用 libtheora，在已准备好 vcpkg 的 PowerShell 中执行以下命令。

```powershell
cmake --preset "Windows Config MSVC 2026" -B out/theora -DUSE_THEORA=ON
cmake --build out/theora --config Release
```

此选项会启用 vcpkg 的 `theora` 特性。FFmpeg 仍负责解复用和音频解码，必须保留 `USE_FFMPEG=ON`。若 libtheora 无法打开视频流，播放器会尝试 FFmpeg。如何确认实际选择见[Theora 回归](tests/autotest.md#theora)。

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

构建问题请到[主仓反馈](https://github.com/FishyWorks/krkrsdl3/issues/new/choose)。附上 `git rev-parse HEAD`、`git -C cpp rev-parse HEAD`、工具链版本、构建命令和第一条错误信息。删除日志中的个人信息。

分发前请阅读 [LICENSE](LICENSE)、[核心许可](https://github.com/FishyWorks/krkrsdl3/blob/7479c238869a7fe49f30a8f4a35d8952663e9e18/LICENSE) 和第三方库许可。
