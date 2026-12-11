# AD5M PLA profiles for AI-assisted slicing

Flashforge Adventurer 5M（純正ファームウェア）と Orca-Flashforge 向けの
PLAプロファイル、AIエージェント向け作業手順、3MF生成・G-code検証ツールです。
**日本語で依頼して、別のAIでも設定の根拠と検証手順を引き継げること**を目的にしています。

対象は標準AD5M・テクスチャPEI・PLAです。ノズルは実際に装着した径を選びます。
0.6 mmは継続使用してきた設定を基準にしたものです。ただし最新の清掃動作を含め、
印刷成功率の統計的な保証はありません。0.25/0.4 mmは未実機検証の派生設定です。

| ノズル | 積層 / 初層 mm | 基本線幅 mm | 最大流量 mm³/s | 状態 |
|---|---|---|---|---|
| 0.25 | 0.12 / 0.14 | 0.30 | 3 | 試験片から確認 |
| 0.4 | 0.20 / 0.20 | 0.45 | 8 | 試験片から確認 |
| 0.6 | 0.36 / 0.24 | 0.80 | 16 | 使用設定由来・汎用化後は再確認 |

共通：PLA 225℃、ベッド65℃、初層12/15 mm/s、初層加速度200 mm/s²、
外周3周、インフィル30% gyroid、上下5層、サポート・ブリムなし、初期冷却を抑制。
壁の実厚はノズルで変わります。設計強度が必要な部品は周数・実厚を個別に確認してください。
小径ノズルで0.6 mmと同じ時間・強度になるわけではありません。

開始動作は高さ10 mmで180℃待ち→1 mmリトラクト→225℃待ち→
移動しながらL字往復パージ→押し出さずに拭き取り。
小径用のパージ量は線幅と高さに合わせて減らしています。
純正ファームウェアがファイル実行前に行う準備動作は、このG-codeでは変更できません。

## AIに渡す依頼の例

> このリポジトリのAGENTS.mdを読み、添付STLをAD5M・PLA・実装ノズル0.6 mmで
> スライスしてください。向きと初層・張り出しを確認し、G-codeを検証してください。
> モデルは改変せず、印刷時間を報告。印刷開始はしないでください。

## 使い始める

Python 3.10以上と、Flashforge AD5Mのベンダープロファイルを含むOrca-Flashforgeを用意。

```sh
python -m pip install -r requirements.txt
python scripts/example.py
python scripts/prepare.py --resources "<Orcaのresources/profiles>" --nozzle 0.6 --layout out/layout.json --out out/coupon-06.3mf
```

Windowsの一般的なresources指定例は `C:/Program Files/Flashforge/Orca-Flashforge/resources/profiles`。
生成した3MFをOrcaで「プロジェクトとして開く」→プレビュー確認→スライス→G-codeエクスポート。

```sh
python scripts/audit.py out/coupon-06.gcode --nozzle 0.6
# 保存先を自分のUSBに置き換える。ドライブ文字は固定しない。
python scripts/audit.py out/coupon-06.gcode --nozzle 0.6 --usb "<USBのルート>"
```

通常のプリセットとして使う場合は、`profiles/<径>/machine.json`、`process.json`、
`filament.json`をOrcaの「設定をインポート」から読み込み、3種類とも選択してください。
ベンダーの親設定が見つからない場合は停止してインストール構成を確認します。
生成3MF経由がこのリポジトリの推奨経路です。設定画面の名称はバージョンで異なります。

- [AI向け詳細手順](docs/WORKFLOW.md)
- [検証状態と限界](docs/VALIDATION.md)
- [設定の根拠・一次資料](docs/SOURCES.md)

本リポジトリは元モデル、プリンターIP、認証情報、完成品のG-codeを含みません。
スクリプトはプリンターに接続せず、印刷を開始しません。
