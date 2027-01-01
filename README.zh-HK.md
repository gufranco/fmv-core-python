<div align="center">

# fmv-core-python

<strong>同一家族的全動態影片播放器<br>
共用的烘焙與量度程式碼。</strong>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-Hans.md) | 繁體中文 (香港)

[![ci](https://img.shields.io/github/actions/workflow/status/gufranco/fmv-core-python/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/gufranco/fmv-core-python?style=flat-square&label=release)](https://github.com/gufranco/fmv-core-python/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/gufranco/fmv-core-python?style=flat-square&label=license)](LICENSE)

</div>

<p align="center">
  <a href="#試一試"><strong>試一試</strong></a> |
  <a href="#包含的內容"><strong>包含的內容</strong></a> |
  <a href="#播放器如何使用它"><strong>播放器如何使用它</strong></a> |
  <a href="#參與開發"><strong>參與開發</strong></a>
</p>

---

有兩個播放器，在從來不是為播放影片而設的主機上播放影片：Neo Geo 上的 [neogeo-media-player](https://github.com/gufranco/neogeo-media-player)，以及 Sega Master System 和 Game Gear 上的 [smsgg-media-player](https://github.com/gufranco/smsgg-media-player)。兩者都以離線方式把影片烘焙成主機能重播的數據。烘焙過程中不受硬件限制的部分，全部只在這裏保留一份。家族的規則，以及哪些內容屬於核心、哪些屬於播放器，見 [FAMILY.md](FAMILY.md)。

## 試一試

需要 [uv](https://docs.astral.sh/uv/)，以及在路徑中的 `ffmpeg` 和 `ffprobe`。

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

它會印出：

```text
256 192 12.0 2.0
Traits(bars=None, interlaced=False, pixel_aspect=1.0, matrix=())
0.500 0.002
```

最後一行把黑白棋盤格與均勻的灰色作比較。逐像素看，兩者相差很遠，為 0.500。像眼睛看細小的點那樣，在線性光上模糊之後，兩者幾乎相同，為 0.002。有抖動的畫面以第二個數字評判。

## 包含的內容

### 讀取影片

| 模組 | 作用 |
|:--|:--|
| [`fmvcore/ffmpeg.py`](fmvcore/ffmpeg.py) | 探測來源，為一串濾鏡建構 ffmpeg 指令，並在設定上限內逐格輸出完整的 RGB 畫面；解碼器失敗或最後一格不完整時會拒絕 |
| [`fmvcore/source.py`](fmvcore/source.py) | 在縮放畫面之前，找出來源中燒錄的黑邊，並判斷它是否隔行掃描 |
| [`fmvcore/traits.py`](fmvcore/traits.py) | 每次烘焙只讀取一次來源自帶的特性：黑邊、隔行場、像素形狀和色彩矩陣 |
| [`fmvcore/stages.py`](fmvcore/stages.py) | 所有解碼共用的濾鏡階段：準確的色彩轉換、沒有註明矩陣的高清影片、去隔行、由任何形狀填滿光柵，以及穩定的黑色 |
| [`fmvcore/subtitles.py`](fmvcore/subtitles.py) | 解析 SubRip 檔案，裁去重疊的字幕，尋找某一刻的字幕，按欄數換行，並把螢幕放不下的字幕分成連續幾段 |

### 繪製畫面並評分

| 模組 | 作用 |
|:--|:--|
| [`fmvcore/colour.py`](fmvcore/colour.py) | sRGB 至 Oklab 的轉換、以同一固定參考為烘焙評分的逐像素 Oklab 誤差與模糊後 Oklab 誤差，以及單獨在線性光上的模糊 |
| [`fmvcore/dots.py`](fmvcore/dots.py) | 重新繪製圖塊中的點，包括共用的圖塊，令模糊之後的畫面最接近來源 |
| [`fmvcore/dither.py`](fmvcore/dither.py) | 與圖塊對齊的 8x8 Bayer 有序抖動，在調色盤中最接近的兩種顏色之間，或在十六個圖案候選之間進行 |

### 聲音

| 模組 | 作用 |
|:--|:--|
| [`fmvcore/sound.py`](fmvcore/sound.py) | 以晶片準確的小數取樣率讀取影片的聲音，並與畫面保持同步 |
| [`fmvcore/condition.py`](fmvcore/condition.py) | 在編碼之前調整音軌：去除直流偏移、壓縮、正規化和軟削波，每一步都有自己的開關 |

### 文字

| 模組 | 作用 |
|:--|:--|
| [`fmvcore/font.py`](fmvcore/font.py) | 兩個播放器繪製文字所用的 8x8 字形，存放在 [`fmvcore/glyphs.json`](fmvcore/glyphs.json) |
| [`fmvcore/lettering.py`](fmvcore/lettering.py) | 把一行文字變成像素，並在四周加上一像素的描邊，這就是兩個播放器字幕的樣子 |

### 指令

| 模組 | 作用 |
|:--|:--|
| [`fmvcore/arguments.py`](fmvcore/arguments.py) | 指令列的數值類型：遇到非數字、NaN、無限大或超出播放器範圍的值會拒絕，並指出是哪個旗標；對於由播放器搜尋的值，亦支援 `auto` |
| [`fmvcore/request.py`](fmvcore/request.py) | 檢查指令收到的要求，用一行文字拒絕無法執行的要求，並印出所有播放器共用的提示和摘要 |
| [`fmvcore/exits.py`](fmvcore/exits.py) | 所有指令的結束代碼 |
| [`fmvcore/memory.py`](fmvcore/memory.py) | 按影片自身的位元組以及影響結果的設定，記住搜尋量度到的結果 |
| [`fmvcore/ladder.py`](fmvcore/ladder.py) | 在質素階梯中找出仍放得進的最佳級別；先倍增步幅再二分搜尋，令成本高昂的烘焙次數盡量少 |
| [`fmvcore/scout.py`](fmvcore/scout.py) | 根據短樣本，按成本為影片的各個時段排序 |
| [`fmvcore/video.py`](fmvcore/video.py) | 寫出任何手機和電腦都能播放的預覽影片：按偶數整倍放大的近無損 H.264，或 Matroska 中的無損 FFV1；加入主機播放的聲音，檢查寫出的檔案解碼後與主機畫面相差不超過 5 級，並分辨靜態圖像與影片 |
| [`fmvcore/bundle.py`](fmvcore/bundle.py) | 把播放器的程式庫複製到可直接嵌入的套件，並用範本產生套件的指南 |

### 檢查

| 模組 | 作用 |
|:--|:--|
| [`fmvcore/contract.py`](fmvcore/contract.py) | 把播放器真正的指令列、標頭檔、建置檔、選單和 README 與 [`fmvcore/contract.json`](fmvcore/contract.json) 比較，後者訂明所有播放器共有的行為 |
| [`fmvcore/capture.py`](fmvcore/capture.py) | 把模擬器錄影與重播對齊，量度傳輸時新舊畫面混合的場所佔的比例，以及每一格相對來源的延遲 |
| [`fmvcore/libretro.py`](fmvcore/libretro.py) | 在沒有視窗和聲音的情況下執行 libretro 核心，並傳回它繪製的畫面 |
| [`fmvcore/writetiming.py`](fmvcore/writetiming.py) | 在整個程式中求出兩次連接埠寫入之間最短路徑的週期數，適用於讀取器所描述的任何處理器 |
| [`fmvcore/sdccz80.py`](fmvcore/sdccz80.py) | 為上述檢查讀取 SDCC 的 Z80 列表檔，使用呼叫方提供的連接埠對照表 |
| [`fmvcore/m68kobjdump.py`](fmvcore/m68kobjdump.py) | 為上述檢查讀取 68000 的 objdump 反組譯，並量度匯流排存取之間的間隔 |
| [`fmvcore/clips.py`](fmvcore/clips.py) | 按清單公佈的識別資料核對影片副本，並說明它是另一部影片還是被改動過的影片 |
| [`fmvcore/fetch.py`](fmvcore/fetch.py) | 把影片下載到暫存檔，對暫時性失敗重試，拒絕過大或沒有盡頭的下載，只有通過核對才保留檔案 |
| [`fmvcore/fixture.py`](fmvcore/fixture.py) | 產生每個成員的回歸測試集都會執行的合成片段，已提交為 [`fixtures/synthetic.mp4`](fixtures/synthetic.mp4) |
| [`fmvcore/testing.py`](fmvcore/testing.py) | 家族共用的固定種子 Faker，以及在欠缺工具時略過測試的標記；以變數訂明必需後則不再略過 |
| [`fmvcore/hook.py`](fmvcore/hook.py) | 每個成員都執行的 pre-commit 主體：通用檢查必定執行，播放器檢查在暫存了播放器路徑時執行 |

[`features/`](features) 存放兩個播放器的 README 都載有的功能表，有英文版及各個譯本；播放器的測試會把自己的 README 與它比較。

## 播放器如何使用它

播放器把本儲存庫作為 git 子模組放在自己的根目錄下，並透過 uv 的路徑來源讓它可以匯入。它從不以套件形式發佈。

```bash
git submodule add https://github.com/gufranco/fmv-core-python.git fmv-core-python
```

```toml
[project]
dependencies = ["fmvcore"]

[tool.uv.sources]
fmvcore = { path = "../fmv-core-python", editable = true }
```

因此複製播放器時需要連同子模組：

```bash
git clone --recurse-submodules https://github.com/gufranco/<player>.git
```

## 參與開發

解碼測試需要 `ffmpeg` 和 `ffprobe`，libretro 宿主測試需要可用 `cc` 呼叫的 C 編譯器。

```bash
make hooks
uv run ruff format --check .
uv run ruff check .
uv run mypy fmvcore
FMVCORE_FFMPEG_REQUIRED=1 FMVCORE_CC_REQUIRED=1 uv run python -m pytest --cov=fmvcore --cov-fail-under=100
```

pre-commit 掛鈎執行同樣的四道關卡。沒有 `ffmpeg` 或 `cc` 時，需要它們的測試會略過；設定 `FMVCORE_FFMPEG_REQUIRED=1` 和 `FMVCORE_CC_REQUIRED=1` 後，略過會變成失敗。CI 和掛鈎兩個都會設定。

## 為甚麼可以信任它

在證明並非如此之前，這裏的改動就是對兩個播放器輸出的改動，所以每個播放器在把子模組指向新的核心之前，都會用新的核心執行自己的黃金測試和回歸測試集。

[AGENTS.md](AGENTS.md) 是工程約定，[DESIGN.md](DESIGN.md) 記錄每個模組為何是現在的樣子，[CHANGELOG.md](CHANGELOG.md) 記錄試過但放棄的做法，[RELEASES.md](RELEASES.md) 列出每個版本。版本編號遵循 [Semantic Versioning](https://semver.org/)。[CONTRIBUTING.md](CONTRIBUTING.md) 說明如何提交修改，[SECURITY.md](SECURITY.md) 說明如何私下報告保安問題。

## 授權條款

[MIT](LICENSE).
