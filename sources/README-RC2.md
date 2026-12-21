# Mathematical Sans v1.010 RC 2 · Google Fonts 提出準備

TAPER.DESIGN の Mathematical Sans を、5つのUFOZマスターから組み立てるソース一式。フォントはSIL Open Font License 1.1。検査済みのRC 2バリアブルTTFは `fonts/variable/` に収録。

## ビルド

Python 3.12とGEOS Cライブラリが必要。確認環境のGEOSは3.13.1。リポジトリのルートで、LinuxまたはmacOSのシェルから実行する。

```sh
python3.12 -m venv .venv-build
python3.12 -m venv .venv-fontmake
.venv-build/bin/python -m pip install -r requirements-build.txt
.venv-fontmake/bin/python -m pip install -r requirements-fontmake.txt
./sources/build.sh
```

環境をセットアップした後のビルドコマンドは `./sources/build.sh`。

出力は `fonts/MathematicalSans[wght].ttf`。3,342,704バイト。既定の400を含むウェイト軸は200–700。ビルドは出力ファイルを作成する前に、RC 2候補と同じSHA-256であることを確認する。既存ファイルへの上書きは行わず、別の出力先は `--output` で指定できる。

```text
ffd034a93cd5f9497ab41963c83b624955c9e79be719134ca0c3ab6fe2b6f708
```

FontmakeがUFOZから5マスターを作り、PythonスクリプトがバリアブルTTFの生成、輪郭修正、部品化と軽量化を行う。ビルドは同梱した入力から始まり、既存のTTFを入力に要求しない。候補を再現する際は基準TTFの生成日時を固定する。

### 再現性の確認

5つのUFOZの `features.fea` で、`i`・`j`・`į` に対する `ccmp` の3つの置換を、同じ入力・出力の1つのルールにまとめた。これにより、文字置換テーブル（GSUB）が検査済み候補と同じ形式で生成される。Fontmake側も、試験に使用したFontTools 4.61.1に固定した。

修正版ソースZIPを新規展開し、同梱の5つのUFOZから `build.py` で通しビルドを実行した。出力は検査済みRC 2のTTFと3,342,704バイトすべて一致した。今回のZIPでは、検証に使ったソースとスクリプト一式を相対配置ごと `sources/` に移し、`sources/build.sh` から呼び出すようにした。

生成されたTTFは、リポジトリに含まれる検査済みTTFと `cmp` で照合できる。

```sh
cmp 'fonts/MathematicalSans[wght].ttf' 'fonts/variable/MathematicalSans[wght].ttf'
```

詳細は `qa/rc2/Build-Verification.json` を参照。

## 編集元の来歴

`sources/release-1009-public/upload/sources/` のUFOZは、v1.009のTTFから書き出した編集可能な中間形式。今回のバリアブル版で使う入力と、その後の修正を適用するPythonコードは同梱した。v1.009の記録が言及する元のHTML/Python設計ソース一式は、今回確認した作業コピーから特定できなかった。公開リポジトリにまとめる時点でその来歴と、今後どれを継続編集するかを明記する。

## Google Fonts向けの確認

- 506 Unicodeコードポイントを収録。glyphsets 1.1.3のGF Latin Core 319コードポイントはすべて収録。
- 最終TTFの分割補間検査は506文字で結果を取得。輪郭開始点に関する指摘が47字形に111件。
- Google Fontsプロファイルの補間以外の206チェックは、警告6件でFAIL・ERROR・FATALは0件。残る警告には容量、言語シェーピング、サブセット、輪郭区間の重複、vendor ID、avarが含まれる。
- ビルドは `sources/build.sh` からFontmakeとPythonを呼び出す。Google Fonts向けのカタログメタデータは別の下書きZIPにあり、提出するソースのコミットと配信設定は未確定。

確認結果は `qa/rc2/` を参照。Google Fontsの審査や公開リポジトリへの反映は、別途行う。
