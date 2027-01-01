<div align="center">

# fmv-core-python

<strong>一つのファミリーに属するフルモーションビデオプレイヤーが<br>
共有する、ベイカーと測定のコード。</strong>

[English](README.md) | 日本語 | [简体中文](README.zh-Hans.md) | [繁體中文 (香港)](README.zh-HK.md)

[![ci](https://img.shields.io/github/actions/workflow/status/gufranco/fmv-core-python/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/gufranco/fmv-core-python?style=flat-square&label=release)](https://github.com/gufranco/fmv-core-python/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/gufranco/fmv-core-python?style=flat-square&label=license)](LICENSE)

</div>

<p align="center">
  <a href="#試してみる"><strong>試してみる</strong></a> |
  <a href="#収録しているもの"><strong>収録しているもの</strong></a> |
  <a href="#プレイヤーからの使い方"><strong>プレイヤーからの使い方</strong></a> |
  <a href="#開発"><strong>開発</strong></a>
</p>

---

映像の再生を想定していないコンソールで映像を再生する、2つのプレイヤーがあります。Neo Geo用の[neogeo-media-player](https://github.com/gufranco/neogeo-media-player)と、Sega Master SystemおよびGame Gear用の[smsgg-media-player](https://github.com/gufranco/smsgg-media-player)です。どちらも映像をオフラインでベイクし、コンソールが再生できるデータに変換します。その工程のうち、ハードウェアに左右されない部分はすべて、ここに1つだけ置かれています。ファミリーの規則と、コアとプレイヤーのどちらに何を置くかは[FAMILY.md](FAMILY.md)にあります。

## 試してみる

[uv](https://docs.astral.sh/uv/)と、パスの通った`ffmpeg`および`ffprobe`が必要です。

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

次のように表示されます。

```text
256 192 12.0 2.0
Traits(bars=None, interlaced=False, pixel_aspect=1.0, matrix=())
0.500 0.002
```

最後の行は、白黒の市松模様と均一な灰色を比較しています。ピクセル単位では0.500と大きく離れています。目が細かい点をぼかして見るのと同じように線形光でぼかすと、0.002でほぼ同じです。ディザをかけた映像は2つ目の数値で判断します。

## 収録しているもの

### 映像の読み込み

| モジュール | 内容 |
|:--|:--|
| [`fmvcore/ffmpeg.py`](fmvcore/ffmpeg.py) | ソースを調べ、フィルターチェーン用のffmpegコマンドを組み立て、上限付きでRGBフレームを1枚単位で流します。失敗したデコーダーや、途中で切れた最後のフレームは拒否します |
| [`fmvcore/source.py`](fmvcore/source.py) | 映像を拡大縮小する前に、ソースに焼き込まれた黒帯と、インターレースかどうかを調べます |
| [`fmvcore/traits.py`](fmvcore/traits.py) | ソースが持つ性質を、ベイクごとに一度だけ読み取ります。黒帯、インターレース、ピクセルの形、カラーマトリクスです |
| [`fmvcore/stages.py`](fmvcore/stages.py) | すべてのデコードが共有するフィルター段です。正確な色変換、マトリクスの指定がないHD映像、インターレース解除、どの形からでもラスターを満たす処理、黒の安定化を行います |
| [`fmvcore/subtitles.py`](fmvcore/subtitles.py) | SubRipファイルを解析し、重なる字幕を切り詰め、ある時点の字幕を探し、指定した桁数で折り返し、画面に長すぎる字幕を連続する複数の字幕に分けます |

### 映像の描画と採点

| モジュール | 内容 |
|:--|:--|
| [`fmvcore/colour.py`](fmvcore/colour.py) | sRGBからOklabへの変換と、1つの固定した基準に対してベイクを採点するピクセル単位およびぼかし後のOklab誤差、線形光だけでのぼかしです |
| [`fmvcore/dots.py`](fmvcore/dots.py) | 共有タイルも含めてタイルの点を描き直し、ぼかした後の映像がソースに最も近くなるようにします |
| [`fmvcore/dither.py`](fmvcore/dither.py) | タイルにそろえた8x8のBayerによる組織的ディザです。パレット内の最も近い2色の間、または16通りのパターン候補の間で働きます |

### 音声

| モジュール | 内容 |
|:--|:--|
| [`fmvcore/sound.py`](fmvcore/sound.py) | 映像と歩調を合わせ、チップの正確な小数のレートで映像の音声を読み取ります |
| [`fmvcore/condition.py`](fmvcore/condition.py) | エンコード前にサウンドトラックを整えます。直流成分の除去、圧縮、正規化、ソフトクリップを、それぞれ個別に切り替えられます |

### 文字

| モジュール | 内容 |
|:--|:--|
| [`fmvcore/font.py`](fmvcore/font.py) | 両プレイヤーが文字の描画に使う8x8の字形です。データは[`fmvcore/glyphs.json`](fmvcore/glyphs.json)にあります |
| [`fmvcore/lettering.py`](fmvcore/lettering.py) | 1行の文字を、周囲に1ピクセルの縁を付けたピクセルにします。両プレイヤーの字幕の見た目です |

### コマンド

| モジュール | 内容 |
|:--|:--|
| [`fmvcore/arguments.py`](fmvcore/arguments.py) | コマンドラインの値の型です。数値でないもの、NaN、無限大、プレイヤーの範囲外の値を、フラグ名を示して拒否します。プレイヤーが探索する値には`auto`も使えます |
| [`fmvcore/request.py`](fmvcore/request.py) | コマンドへの要求を確認し、受け付けられないものは1行で断り、すべてのプレイヤーが共有する案内と要約を表示します |
| [`fmvcore/exits.py`](fmvcore/exits.py) | すべてのコマンドの終了コードです |
| [`fmvcore/memory.py`](fmvcore/memory.py) | 探索で測定した結果を、映像自体のバイト列と、結果に影響した設定ごとに記録します |
| [`fmvcore/ladder.py`](fmvcore/ladder.py) | 品質ラダーの中で収まる最良の段を探します。刻みを倍にしてから二分探索するため、コストの高いベイクの回数を最小限に抑えます |
| [`fmvcore/scout.py`](fmvcore/scout.py) | 短いサンプルから、映像の各区間をコストの順に並べます |
| [`fmvcore/video.py`](fmvcore/video.py) | どの電話やコンピューターでも再生できるプレビュー動画を書き出します。偶数の整数倍に拡大したほぼ無劣化のH.264か、Matroskaに入れた可逆のFFV1で、コンソールが再生する音声も加えます。書き出したファイルをデコードするとコンソールの映像との差が5レベル以内に収まることを確認し、静止画と映像を区別します |
| [`fmvcore/bundle.py`](fmvcore/bundle.py) | プレイヤーのライブラリをそのまま組み込めるバンドルにコピーし、テンプレートからバンドルのガイドを作ります |

### 検査

| モジュール | 内容 |
|:--|:--|
| [`fmvcore/contract.py`](fmvcore/contract.py) | プレイヤーの実際のコマンドライン、ヘッダー、ビルドファイル、メニュー、READMEを、すべてのプレイヤーが共有する動作を定めた[`fmvcore/contract.json`](fmvcore/contract.json)と比較します |
| [`fmvcore/capture.py`](fmvcore/capture.py) | エミュレーターの録画をリプレイと位置合わせし、転送中に新旧のフレームが混ざったフィールドの割合と、各フレームのソースに対する遅れを測ります |
| [`fmvcore/libretro.py`](fmvcore/libretro.py) | libretroコアを、ウィンドウも音もなしで動かし、描画されたフレームを返します |
| [`fmvcore/writetiming.py`](fmvcore/writetiming.py) | プログラム全体で、ポート書き込みの間の最短経路をサイクル数で求めます。読み取り側が記述すれば、どのプロセッサーでも扱えます |
| [`fmvcore/sdccz80.py`](fmvcore/sdccz80.py) | その探索のために、呼び出し側のポートマップを使ってSDCCのZ80リスティングを読みます |
| [`fmvcore/m68kobjdump.py`](fmvcore/m68kobjdump.py) | その探索のために68000のobjdump逆アセンブルを読み、バスアクセスの間隔を測ります |
| [`fmvcore/clips.py`](fmvcore/clips.py) | 映像のコピーを、マニフェストが公開する識別情報と照合し、別の映像なのか、改変されたものなのかを示します |
| [`fmvcore/fetch.py`](fmvcore/fetch.py) | 映像を一時ファイルに取得し、一時的な失敗は再試行し、大きすぎるものや終わらないダウンロードは拒否し、検証に通った場合だけファイルを残します |
| [`fmvcore/fixture.py`](fmvcore/fixture.py) | すべてのメンバーの回帰セットで使う合成クリップを作ります。[`fixtures/synthetic.mp4`](fixtures/synthetic.mp4)としてコミット済みです |
| [`fmvcore/testing.py`](fmvcore/testing.py) | ファミリー共通のシード付きFakerと、ツールがないテストをスキップするマーカーです。変数で必須にすると、スキップせずに失敗します |
| [`fmvcore/hook.py`](fmvcore/hook.py) | すべてのメンバーが実行するpre-commitの本体です。共通の検査は常に、プレイヤーの検査はプレイヤーのパスがステージされたときに実行します |

[`features/`](features)には、両プレイヤーのREADMEに載せる機能表が、英語と各翻訳で入っています。プレイヤーのテストは、自身のREADMEをこの表と比較します。

## プレイヤーからの使い方

プレイヤーは、このリポジトリをルート直下のgitサブモジュールとして持ち、uvのパスソースを通じてインポートできるようにします。パッケージとして公開することはありません。

```bash
git submodule add https://github.com/gufranco/fmv-core-python.git fmv-core-python
```

```toml
[project]
dependencies = ["fmvcore"]

[tool.uv.sources]
fmvcore = { path = "../fmv-core-python", editable = true }
```

そのため、プレイヤーをクローンするときはサブモジュールも必要です。

```bash
git clone --recurse-submodules https://github.com/gufranco/<player>.git
```

## 開発

デコードのテストには`ffmpeg`と`ffprobe`が、libretroホストのテストには`cc`として使えるCコンパイラーが必要です。

```bash
make hooks
uv run ruff format --check .
uv run ruff check .
uv run mypy fmvcore
FMVCORE_FFMPEG_REQUIRED=1 FMVCORE_CC_REQUIRED=1 uv run python -m pytest --cov=fmvcore --cov-fail-under=100
```

pre-commitフックも同じ4つのゲートを実行します。`ffmpeg`や`cc`がない場合、それらを必要とするテストはスキップされます。`FMVCORE_FFMPEG_REQUIRED=1`と`FMVCORE_CC_REQUIRED=1`を設定すると、スキップが失敗に変わります。CIとフックは両方を設定します。

## 信頼できる理由

ここでの変更は、そうでないと示されるまでは両プレイヤーの出力の変更とみなします。そのため各プレイヤーは、参照するコミットを新しいコアへ進める前に、ゴールデンテストと回帰セットを新しいコアで実行します。

[AGENTS.md](AGENTS.md)はエンジニアリング上の取り決め、[DESIGN.md](DESIGN.md)は各モジュールがなぜその形なのか、[CHANGELOG.md](CHANGELOG.md)は試して採用しなかったこと、[RELEASES.md](RELEASES.md)はすべてのバージョンの記録です。バージョンは[Semantic Versioning](https://semver.org/)に従います。変更の送り方は[CONTRIBUTING.md](CONTRIBUTING.md)、セキュリティ上の問題を非公開で報告する方法は[SECURITY.md](SECURITY.md)にあります。

## ライセンス

[MIT](LICENSE).
