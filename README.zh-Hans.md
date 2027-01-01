<div align="center">

# fmv-core-python

<strong>同一家族的全动态视频播放器<br>
共用的烘焙与测量代码。</strong>

[English](README.md) | [日本語](README.ja.md) | 简体中文 | [繁體中文 (香港)](README.zh-HK.md)

[![ci](https://img.shields.io/github/actions/workflow/status/gufranco/fmv-core-python/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/gufranco/fmv-core-python?style=flat-square&label=release)](https://github.com/gufranco/fmv-core-python/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/gufranco/fmv-core-python?style=flat-square&label=license)](LICENSE)

</div>

<p align="center">
  <a href="#试一试"><strong>试一试</strong></a> |
  <a href="#包含的内容"><strong>包含的内容</strong></a> |
  <a href="#播放器如何使用它"><strong>播放器如何使用它</strong></a> |
  <a href="#参与开发"><strong>参与开发</strong></a>
</p>

---

有两个播放器在从未打算播放影片的主机上播放影片：Neo Geo 上的 [neogeo-media-player](https://github.com/gufranco/neogeo-media-player)，以及 Sega Master System 和 Game Gear 上的 [smsgg-media-player](https://github.com/gufranco/smsgg-media-player)。它们都离线把影片烘焙成主机可以重放的数据。烘焙过程中不受硬件限制的部分，全都只在这里保留一份。家族的规则，以及哪些内容属于核心、哪些属于播放器，见 [FAMILY.md](FAMILY.md)。

## 试一试

需要 [uv](https://docs.astral.sh/uv/)，以及在路径中的 `ffmpeg` 和 `ffprobe`。

```bash
git clone https://github.com/gufranco/fmv-core-python.git
cd fmv-core-python
uv run python - <<'PY'
from pathlib import Path

import numpy as np
from fmvcore import colour, ffmpeg, traits

film = Path("fixtures/synthetic.mp4")
info = ffmpeg.probe(film)
print(info.width, info.height, info.fps, info.duration)
print(traits.traits_of(film, start=0.0, duration=2.0))

grey = np.full((1, 64, 64, 3), 188, dtype=np.uint8)
dots = np.zeros_like(grey)
dots[:, ::2, ::2] = dots[:, 1::2, 1::2] = 255
print(f"{colour.oklab_error(dots, grey):.3f} {colour.blurred_error(dots, grey):.3f}")
PY
```

它会输出：

```text
256 192 12.0 2.0
Traits(bars=None, interlaced=False, pixel_aspect=1.0, matrix=())
0.500 0.002
```

最后一行把黑白棋盘格与均匀的灰色作比较。逐像素看，两者相差很远，为 0.500。像眼睛看细小的点那样，在线性光上模糊之后，两者几乎相同，为 0.002。带抖动的画面以第二个数字来评判。

## 包含的内容

### 读取影片

| 模块 | 作用 |
|:--|:--|
| [`fmvcore/ffmpeg.py`](fmvcore/ffmpeg.py) | 探测源视频，为一串滤镜构建 ffmpeg 命令，并在设定上限内逐帧输出完整的 RGB 画面；解码器失败或最后一帧不完整时会拒绝 |
| [`fmvcore/source.py`](fmvcore/source.py) | 在缩放画面之前，找出源视频中烧录的黑边，并判断它是否为隔行扫描 |
| [`fmvcore/traits.py`](fmvcore/traits.py) | 每次烘焙只读取一次源视频自带的特性：黑边、隔行场、像素形状和色彩矩阵 |
| [`fmvcore/stages.py`](fmvcore/stages.py) | 所有解码共用的滤镜阶段：精确的色彩转换、未注明矩阵的高清影片、去隔行、从任意形状填满光栅，以及稳定的黑色 |
| [`fmvcore/subtitles.py`](fmvcore/subtitles.py) | 解析 SubRip 文件，裁掉重叠的字幕，查找某一时刻的字幕，按列数换行，并把屏幕放不下的字幕拆成连续的几条 |

### 绘制画面并评分

| 模块 | 作用 |
|:--|:--|
| [`fmvcore/colour.py`](fmvcore/colour.py) | sRGB 到 Oklab 的转换、以同一固定参考为烘焙评分的逐像素 Oklab 误差与模糊后 Oklab 误差，以及单独在线性光上的模糊 |
| [`fmvcore/dots.py`](fmvcore/dots.py) | 重新绘制图块中的点，包括共用的图块，使模糊之后的画面最接近源视频 |
| [`fmvcore/dither.py`](fmvcore/dither.py) | 与图块对齐的 8x8 Bayer 有序抖动，在调色板中最接近的两种颜色之间，或在十六个图案候选之间进行 |

### 声音

| 模块 | 作用 |
|:--|:--|
| [`fmvcore/sound.py`](fmvcore/sound.py) | 以芯片精确的小数采样率读取影片的声音，并与画面保持同步 |
| [`fmvcore/condition.py`](fmvcore/condition.py) | 在编码之前调整音轨：去除直流偏移、压缩、归一化和软削波，每一步都有自己的开关 |

### 文字

| 模块 | 作用 |
|:--|:--|
| [`fmvcore/font.py`](fmvcore/font.py) | 两个播放器绘制文字所用的 8x8 字形，存放在 [`fmvcore/glyphs.json`](fmvcore/glyphs.json) 中 |
| [`fmvcore/lettering.py`](fmvcore/lettering.py) | 把一行文字变成像素，并在周围加上一像素的描边，这就是两个播放器字幕的样子 |

### 命令

| 模块 | 作用 |
|:--|:--|
| [`fmvcore/arguments.py`](fmvcore/arguments.py) | 命令行的取值类型：遇到非数字、NaN、无穷大或超出播放器范围的值会拒绝，并指出是哪个参数；对于由播放器搜索的值，还支持 `auto` |
| [`fmvcore/request.py`](fmvcore/request.py) | 检查命令收到的请求，用一行文字拒绝无法执行的请求，并输出所有播放器共用的提示和摘要 |
| [`fmvcore/exits.py`](fmvcore/exits.py) | 所有命令的退出码 |
| [`fmvcore/memory.py`](fmvcore/memory.py) | 按影片自身的字节以及影响结果的设置，记住搜索测得的结果 |
| [`fmvcore/ladder.py`](fmvcore/ladder.py) | 在画质阶梯中找出仍能放下的最佳档位；先倍增步长再二分查找，让代价高昂的烘焙次数尽量少 |
| [`fmvcore/scout.py`](fmvcore/scout.py) | 根据短样本，按开销为影片的各个窗口排序 |
| [`fmvcore/video.py`](fmvcore/video.py) | 写出任何手机和电脑都能播放的预览视频：按偶数整倍放大的近无损 H.264，或 Matroska 中的无损 FFV1；加入主机播放的声音，检查写出的文件解码后与主机画面相差不超过 5 级，并区分静态图像与影片 |
| [`fmvcore/bundle.py`](fmvcore/bundle.py) | 把播放器的库复制到可直接接入的库包中，并用模板生成库包的指南 |

### 检查

| 模块 | 作用 |
|:--|:--|
| [`fmvcore/contract.py`](fmvcore/contract.py) | 把播放器真实的命令行、头文件、构建文件、菜单和 README 与 [`fmvcore/contract.json`](fmvcore/contract.json) 比较，后者规定所有播放器共有的行为 |
| [`fmvcore/capture.py`](fmvcore/capture.py) | 把模拟器录像与重放对齐，测量传输时新旧画面混合的场所占的比例，以及每一帧相对源视频的延迟 |
| [`fmvcore/libretro.py`](fmvcore/libretro.py) | 在没有窗口和声音的情况下运行 libretro 核心，并返回它绘制的帧 |
| [`fmvcore/writetiming.py`](fmvcore/writetiming.py) | 在整个程序中求出两次端口写入之间最短路径的周期数，适用于读取器所描述的任何处理器 |
| [`fmvcore/sdccz80.py`](fmvcore/sdccz80.py) | 为上述检查读取 SDCC 的 Z80 列表文件，使用调用方提供的端口映射 |
| [`fmvcore/m68kobjdump.py`](fmvcore/m68kobjdump.py) | 为上述检查读取 68000 的 objdump 反汇编，并测量总线访问之间的间隔 |
| [`fmvcore/clips.py`](fmvcore/clips.py) | 按清单公布的标识校验影片副本，并说明它是另一部影片还是被改动过的影片 |
| [`fmvcore/fetch.py`](fmvcore/fetch.py) | 把影片下载到临时文件，对暂时性失败进行重试，拒绝过大或没有尽头的下载，只有通过校验才保留文件 |
| [`fmvcore/fixture.py`](fmvcore/fixture.py) | 生成每个成员的回归集都会运行的合成片段，已提交为 [`fixtures/synthetic.mp4`](fixtures/synthetic.mp4) |
| [`fmvcore/testing.py`](fmvcore/testing.py) | 家族共用的固定种子 Faker，以及在缺少工具时跳过测试的标记；用变量声明必需后则不再跳过 |
| [`fmvcore/hook.py`](fmvcore/hook.py) | 每个成员都运行的 pre-commit 主体：通用检查始终运行，播放器检查在暂存了播放器路径时运行 |

[`features/`](features) 存放两个播放器的 README 都包含的功能表，有英文版和各个译本；播放器的测试会把自己的 README 与它比较。

## 播放器如何使用它

播放器把本仓库作为 git 子模块放在自己的根目录下，并通过 uv 的路径来源让它可以导入。它从不作为软件包发布。

```bash
git submodule add https://github.com/gufranco/fmv-core-python.git fmv-core-python
```

```toml
[project]
dependencies = ["fmvcore"]

[tool.uv.sources]
fmvcore = { path = "../fmv-core-python", editable = true }
```

因此克隆播放器时需要带上子模块：

```bash
git clone --recurse-submodules https://github.com/gufranco/<player>.git
```

## 参与开发

解码测试需要 `ffmpeg` 和 `ffprobe`，libretro 宿主测试需要可用 `cc` 调用的 C 编译器。

```bash
make hooks
uv run ruff format --check .
uv run ruff check .
uv run mypy fmvcore
FMVCORE_FFMPEG_REQUIRED=1 FMVCORE_CC_REQUIRED=1 uv run python -m pytest --cov=fmvcore --cov-fail-under=100
```

pre-commit 钩子运行同样的四道门禁。没有 `ffmpeg` 或 `cc` 时，需要它们的测试会跳过；设置 `FMVCORE_FFMPEG_REQUIRED=1` 和 `FMVCORE_CC_REQUIRED=1` 后，跳过会变成失败。CI 和钩子两个都会设置。

## 为什么可以信任它

在证明并非如此之前，这里的改动就是对两个播放器输出的改动，因此每个播放器在把子模块指向新的核心之前，都会用新的核心运行自己的黄金测试和回归集。

[AGENTS.md](AGENTS.md) 是工程约定，[DESIGN.md](DESIGN.md) 记录每个模块为何是现在的样子，[CHANGELOG.md](CHANGELOG.md) 记录尝试过又放弃的做法，[RELEASES.md](RELEASES.md) 列出每个版本。版本号遵循 [Semantic Versioning](https://semver.org/)。[CONTRIBUTING.md](CONTRIBUTING.md) 说明如何提交修改，[SECURITY.md](SECURITY.md) 说明如何私下报告安全问题。

## 许可证

[MIT](LICENSE).
