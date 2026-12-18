# 介绍

krkrsdl3的构建系统仓库，目前支持 windows/linux/android/WebAssembly/HarmonyOS/macOS/IOS系统。

# 目录结构说明

```
📁android/    # 安卓工程文件夹
📁ohos/       # 鸿蒙工程文件夹
📁emscripten/ # wasm依赖外壳
📁cmake/        # cmake编译示例
├── 📄 cmake_console.txt # tjs2编译脚本
├── 📄 cmake_main.txt    # 全量编译脚本
📁cpp/        # 主要代码文件夹
📁Res/   # 程序资源文件
📁script # 各平台的程序构建脚本
📁vcpkg/ # 自定义vcpkg依赖
📄.clang-format # 格式化代码风格定义文件
📄CMakeLists.txt/CMakePresets.json # CMake配置文件
📄vcpkg.json/vcpkg-configuration.json # vcpkg配置文件
```

# 外部环境依赖

- cmake/ninja:跨平台构建工具
- vcpkg:包管理工具
- LLVM-MinGW / Visual Studio 2022 或 2026（x64）用于 Windows 构建
- Android SDK/Android NDK:安卓构建工具链
- Emscripten SDK:WebAssembly构建工具链
- DevEco Studio:鸿蒙开发工具
- Xcode/Apple Command Line Tools:macOS 构建可用 CLT；iOS 需要完整 Xcode/iOS SDK。

## Windows x64 · MSVC

安装 Git、Visual Studio 的“使用 C++ 的桌面开发”工作负载和 Windows SDK。VS 2022 使用 CMake 3.28 或更高版本，VS 2026 使用 CMake 4.2 或更高版本。从仓库根目录的 PowerShell 运行下列命令。

```powershell
git submodule update --init --recursive
./script/prepare-vcpkg.ps1
./script/build-windows-msvc.bat 2026
```

- 准备脚本读取 `vcpkg.json` 的 `builtin-baseline`，在 `out` 下单独检出该版本并运行配套的 bootstrap。首次运行需要网络。重复执行会检查提交和工具版本，仅在当前 PowerShell 会话设置 `VCPKG_ROOT`。已有匹配的环境时可以直接使用它。
- VS 2022 可传 `2022` 或省略参数，产物位于 `out/windows-msvc/Release`。VS 2026 使用 `out/windows-msvc-2026/Release`。更换编译器或工具链时请使用新的构建目录，防止沿用旧缓存。
- 如遇 vcpkg 工具元数据版本错误，请核对注册表与工具版本。网络下载中断可在网络恢复后重试同一命令。

也可以分别配置、编译和运行解码器检查。VS 2022 使用下列名称去掉末尾的 ` 2026`。

```powershell
cmake --preset "Windows Config MSVC 2026"
cmake --build --preset "Windows Debug Build MSVC 2026"
cmake --build --preset "Windows Release Build MSVC 2026"
cmake --build --preset "Windows Debug Build MSVC 2026" --target check_bpg
cmake --build --preset "Windows Release Build MSVC 2026" --target check_bpg
```

更多验证步骤见[离屏回归测试](tests/autotest.md)。

# 补充说明

系统越复杂问题就越难以排除，所以非必要时请保持当前的构建系统