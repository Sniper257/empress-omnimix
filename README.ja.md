# EMPRESS OMNIMIX

[English](README.md) | **日本語** | [한국어](README.ko.md)

OMNIMIX は、アーケード版 IIDX の楽曲を実機の PS2 で遊べるようにするプロジェクトです。PS2 版が発売されなかったアーケードの各バージョンの楽曲を、[EMPRESS MEGAMIX](https://github.com/marysiamzawka/empress-megamix) のビルドに追加します。キー音、譜面、曲名画像、背景ムービーも一緒に追加されます。LEGGENDARIA 譜面は BLACK ANOTHER として遊べます。アーケードのノーツスキンと判定スキンも追加されます。

## はじめに

**まず、動作する EMPRESS MEGAMIX が必要です。** OMNIMIX はゲームを一から作るものではありません。元のプロジェクトで作成済みの MEGAMIX フォルダーに、アーケードの楽曲を追加します。まだ持っていない場合は:

1. [MEGAMIX のガイド](https://github.com/marysiamzawka/empress-megamix/blob/main/docs/guide-ja.md)と[最新の MEGAMIX リリース](https://github.com/marysiamzawka/empress-megamix/releases/latest)を使って作成します。
2. PS2 で起動することを確認します。
3. このページに戻ってきてください。

自分で所有する EMPRESS のディスクと、自分で所有するアーケードのデータも必要です。どちらもここには含まれていません。

> [!NOTE]
> OMNIMIX は非公式のファンプロジェクトです。KONAMI、BEMANI、EMPRESS MEGAMIX や ReMOD の作者とは関係がなく、承認も受けていません。OMNIMIX の不具合をそちらに報告しないでください。

> [!WARNING]
> **このプロジェクトは完全に「バイブコーディング」で作られています。** コードは AI(Claude)が書き、人の指示のもと実機の PS2 で手作業でテストしました。不完全な部分があることを前提に、インポートの前に MEGAMIX フォルダーをバックアップしてください。自己責任でお使いください。

## 機能

- PS2 版以降のすべてのアーケードバージョンの楽曲(キー音と BGM 付き)
- BEGINNER 譜面と LEGGENDARIA 譜面(LEGGENDARIA は BLACK ANOTHER として遊べます)
- 曲名・アーティスト名・ジャンル名の画像
- 選曲ホイールの曲名を、その曲が収録されたスタイルの色で表示（PS2版・アーケード版の全スタイル。EMPRESSの曲は元の色のまま）。ビルダーの「曲名の色...」でオフにしたり、スタイルごとの色を選べます
- アーケードのレーンカバー（SUDDEN+ / LIFT）：ランチャーのスキン設定の「Lane cover」で選択
- 背景ムービー(アーケードでムービーの上に重ねて描かれるアニメーションレイヤーも含む)
- アーケードのノーツスキンと判定スキン(MEGAMIX のスキン設定で選べます)
- アーケードの爆発エフェクト(アーケードの名前で。EMPRESS にもあるものには (AC) が付きます): ランチャーの Skin settings の
  **Explosion** で選ぶと、"in-game setting" に戻すまで両プレイヤーのゲーム内の設定より優先されます
- アーケードのフォルダーボイス: どのスタイルのフォルダーも、開くと名前を読み上げます。ランチャーの **Folder voices** 設定で、
  すべてのフォルダー(スタイル・レベル・アルファベット・DJ レベル・クリアランプなど)をアーケードの 2 人のナレーター
  (ARCADE 1 / ARCADE 2)のどちらかにもできます。
- アーケードの選曲 BGM: ランチャーの Skin settings の **Select music** で選べます(例: ZINRAI (AC))。インポートしたアーケードのバージョンごとに追加されます。
- 難易度ごとにキー音が違う曲も、それぞれの譜面で正しい音が鳴ります
- インポートした曲でも自己ベストグラフと得点率が表示されます
- OMNIMIX ビルダー: すべての手順を 1 つのウィンドウで(英語・日本語・韓国語)
- [ReMOD](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher) に対応(強く推奨)

## 必要なもの

- **作成済みの EMPRESS MEGAMIX フォルダー**(上記参照)を PC 上に。追加したい CS 版のディスクはあらかじめ追加しておいてください。
- **EMPRESS の ISO**(MEGAMIX の作成に使ったものと同じもの)。
- **アーケード版 IIDX のデータ**: ゲームの `contents` フォルダー。`data` と、omnimix の場合は `data_mods` が入っています。
- **[Python](https://www.python.org/downloads/) 3.10 以降。** Linux や macOS では、このガイドの `py` をすべて `python3` に読み替えてください。
- **[ffmpeg](https://ffmpeg.org/download.html)**。ターミナルで `ffmpeg` と入力して動く状態にしておいてください。
- **ディスクの空き容量**: 変換した楽曲は PC 上でも PS2 用ストレージ上でも多くの容量を使います。始める前に空き容量を確認してください。
- **PS2 用ストレージ**: **exFAT** でフォーマットした USB ドライブ、または MMCE デバイス(SD2PSX など)。全曲を入れる場合は、**128GB** 以上の SD カードまたは USB ドライブを使ってください。

楽曲の変換には、PC によっては長い時間がかかります。Ctrl+C でいつでも止められます。同じコマンドをもう一度実行すると、止まったところから続きを行います。

## 1. OMNIMIX をダウンロードする

[最新の OMNIMIX リリース](https://github.com/sniper257/empress-omnimix/releases/latest)から `omnimix.zip` をダウンロードします。
新しい専用のフォルダー(例: `D:\omnimix`)に展開してください。ファイルは同じ場所にまとめておいてください。このガイドのコマンドはすべてそのフォルダーで実行します。

そのフォルダーでターミナルを開きます(エクスプローラーのアドレスバーに `cmd` と入力して Enter)。次に、インポートに必要な Python パッケージをインストールします:

```
py -m pip install -r requirements-arcade.txt
```

あとで OMNIMIX を更新するときは、新しいリリースを新しいフォルダーに展開し、そちらを使ってください。

## かんたんな方法: OMNIMIX ビルダー

そのフォルダーにある `OMNIMIX Builder.pyw` は、下の手順 2〜5 を 1 つのウィンドウで行います。ダブルクリックして起動してください。下の手順と同じく Python と ffmpeg が必要です。Python パッケージは自動でインストールし、Windows では ffmpeg のインストールも提案します。

1. MEGAMIX フォルダー、EMPRESS の ISO、アーケードの `contents` フォルダーを選びます。作業フォルダーは自動で入力されます。
2. 使う場合は、ReMOD の `PS2_IIDX_ReMOD_pnach_PCSX2.zip` と、コピー先の SD カードまたは USB ドライブ上のフォルダーを選びます。
3. PS2 での起動元(MMCE スロット 1、MMCE スロット 2、USB ドライブ)を選びます。PS2 上のパスは自動で入力されます。
4. 「ランチャーの設定...」を押して、映像モード、スキン、フレーム、楽曲フォルダーを選びます。これらはキャッシュの一部なので、ビルド前に設定しておけば PS2 はすぐに起動します。
5. 「開始」を押します。いつでも中止でき、次に「開始」すると続きから進みます。

コピーでは新しいファイルと変更されたファイルだけを追加します。何も削除せず、PS2 がストレージに保存した設定を置き換えることもありません。

## 2. MEGAMIX を OMNIMIX に更新する

アーケードの楽曲には OMNIMIX のランチャーが必要です。同じターミナルで次を実行します:

```
py megamix.py update "D:\ISOs\EMPRESS DVD1.iso" "D:\MEGAMIX"
```

パスは自分の環境に合わせてください(先に EMPRESS の ISO、次に MEGAMIX フォルダー)。楽曲、設定、セーブデータはそのまま残ります。

## 3. アーケードの楽曲をインポートする

同じターミナルで次を実行します:

```
py arcade_import.py "E:\arcade\contents" "D:\MEGAMIX" --out "D:\arcade-batch"
```

- 1 つ目のパスはアーケードの `contents` フォルダー、2 つ目は MEGAMIX フォルダーです。
- `--out` は、変換した楽曲と作業ファイルを置く場所です。**必ず指定し、MEGAMIX フォルダーの外、PC 上の場所にしてください。**途中で止まった処理の続きができ、あとで再インストールするときも変換し直さずにコピーだけで済みます。
- 一部のバージョンだけをインポートするには、`--style` にバージョン番号を付けます(例: `--style 20-25`)。インポートはバージョン 17 から始まります。
- ツールが知らない新しいバージョンがアーケードのデータにある場合は、変換の前にそれぞれの名前を尋ねられます。
- それより前のバージョンは MEGAMIX 自体が扱います。その楽曲を追加するには、対応する PS2 版のディスクで MEGAMIX を作成してください。アーケードの楽曲がそれらのバージョンのフォルダーに混ざることはありません。

1 つのコマンドで、次の順にすべて行います:

1. 楽曲を変換し、MEGAMIX フォルダーにインストールする
2. アーケードのノーツスキン・判定スキン・爆発エフェクトを追加する
3. アーケードのフォルダーボイスと選曲 BGM を追加する
4. 背景ムービーを作成する

アニメーションレイヤー付きのムービーは作成に最も時間がかかります。早く遊びたい場合は、最初は `--skip-movies` を付けて実行してください。あとで同じコマンドを `--skip-movies` なしで実行すると、ムービーが作成されます。作成済みのムービーはそのまま残ります。

一部の楽曲はメッセージを表示してスキップされます。たとえば、音声が PS2 のサウンドメモリーに収まらない楽曲です。それ以外の処理はそのまま続きます。`--out` フォルダーの `batch.json` に、すべての楽曲とその結果が記録されます。

新しいバージョンなど、あとから楽曲を追加するときは、同じコマンドをもう一度実行してください。処理済みの楽曲はスキップされます。

## ReMOD(強く推奨)

RetroGamerMatsu による [ReMOD](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher) は、後のアーケードバージョンのオプションを追加します(LIFT、R-RANDOM、EX-HARD、ASSIST EASY や、FAST/SLOW・フローティングハイスピードなどの詳細オプション)。OMNIMIX は起動時に ReMOD の EMPRESS 用 PCSX2 パッチを自分で適用するため、実機の PS2 でも ReMOD が使えます。

1. [ReMOD v0.5.2](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher/releases/tag/v0.5.2) から **`PS2_IIDX_ReMOD_pnach_PCSX2.zip`** をダウンロードします。OMNIMIX は v0.5.2 向けです。ReMOD の EMPRESS MEGAMIX 用ダウンロード(`MEGAMIX/mods` に入れる `remod` フォルダー)は元の MEGAMIX 用で、OMNIMIX では動きません。ランチャーはそれを読み込まず、その旨を表示します。実機の PS2 でも PCSX2 用 pnach を使ってください。
2. MEGAMIX フォルダーの中に `remod` という名前のフォルダーを作ります。
3. zip の `PS2 IIDX ReMOD pnach (PCSX2)` フォルダーを開き、**`SLPM-55221_44111A43.pnach`**(EMPRESS 用のパッチ)を名前を変えずに `remod` フォルダーへコピーします。フルパスは `MEGAMIX\remod\SLPM-55221_44111A43.pnach` になります。

**EMPRESS の ISO に ReMOD のパッチを当てないでください。** OMNIMIX には改変していない ISO が必要です。パッチは OMNIMIX が自分で適用します。

オンにする設定はありません。パッチがあれば、ランチャーは毎回の起動時に次の 3 つを行います:

- パッチを適用する
- メインメニューに **Gauge auto shift** オプションを表示する
- ReMOD が置き換える機能について、MEGAMIX 独自の同等機能を非表示にする

プレー中は SELECT でフローティングハイスピードとクラシックハイスピードを切り替えられます(ReMOD 自身の機能)。

ReMOD を使うのをやめるには、`remod` フォルダーを削除してください。

ReMOD が読み込まれていないようなら、`launcher.log` を確認してください([ログの取り方](#ログの取り方)を参照)。`ReMOD:` で始まる行に、パッチが見つかって適用されたかどうかが書かれています。

## 4. PC で楽曲リストのキャッシュを作る(強く推奨)

キャッシュがないと、PS2 は最初の起動時に楽曲リストを自分で作成します。全曲を入れていると 1 時間以上かかることがあります。PC なら同じ作業が数分で終わり、PS2 はすぐに起動するようになります。

同じターミナルで、MEGAMIX フォルダーと、PS2 からそのフォルダーを開くときのパスを指定します。

```
py megamix.py cache "D:\MEGAMIX" --game-path mmce1:/MEGAMIX/
```

`--game-path` はデバイスから始めます。MMCE のスロット 1 は `mmce0:`、スロット 2 は `mmce1:`、USB ドライブは `mass:` です。そのあとにデバイス上のフォルダーのパスを続け、最後は `/` で終えます。ランチャーが使うパスと完全に一致していないと、PS2 はこのキャッシュを使わずに自分で作り直します。

楽曲やスキンをインポートしたとき、OMNIMIX を更新したとき、ReMOD を追加・削除したとき、フレームを変えたときは、キャッシュを作り直してください。ノーツスキン・判定スキン・映像モード・オートセーブ・フォルダーボイス・選曲 BGM・レーンの明るさなど、ほかの設定はキャッシュを作り直す必要はありません。PS2 で設定を変えた場合は、先にその `launcher.cfg` を PC のフォルダーにコピーしてください。キャッシュを使う PS2 では、ログを無効にしておいてください(`debug.cfg` の `debug 0`)。

## 5. PS2 用ストレージにコピーする

作業は PC 上のコピーで行います。そのあと MEGAMIX フォルダー全体を USB ドライブまたは MMCE デバイスにコピーしてください。ドライブを抜く前に、Windows で **取り出し** を行ってください。

PC 上の MEGAMIX フォルダーはマスターコピーとして残しておいてください。PS2 用ストレージに問題が起きても、もう一度コピーするだけで済みます。`--out` を付けずにインポートした場合は、MEGAMIX の中に `arcade-batch` フォルダーができています。このフォルダーはゲームでは使わず、とても大きいので、PS2 用ストレージにはコピーしないでください。

## 6. 遊ぶ

MEGAMIX と同じように、homebrew ランチャーから `MEGAMIX.ELF` を起動します。手順 4 のキャッシュがあれば、すぐに起動します。キャッシュがない場合、楽曲を追加したあとの最初の起動では楽曲リストを作成するため、長い時間がかかることがあります。2 回目以降の起動は速くなります。

**楽曲リストの作成中は PS2 の電源を切らないでください。** この処理の間、ランチャーはストレージに書き込みを行っています。電源を切ると、ドライブのファイルシステムが壊れることがあります。

## 既知の問題

- PS2 のメモリーの制限により、読み込み中にフリーズする楽曲があるかもしれません。
- 一部の背景ムービーが、音楽とわずかにずれて再生されることがあります。
- 全楽曲を入れると、楽曲リストのスクロールが遅くなることがあります。
- いくつかの楽曲は PS2 のサウンドメモリーに収まらないため、インポート時にスキップされます。

## トラブルシューティング

- **フォルダーが見つからない・無効だと表示される:** `arcade_import.py` に指定した 2 つのパスを確認してください。1 つ目は `data` が入っているフォルダー、2 つ目は MEGAMIX フォルダー(`EMPRESS` フォルダーが入っています)です。
- **`ffmpeg` が見つからない:** インストールしてから、PATH が反映されるように新しいターミナルを開いてください。
- **インポートが止まった、または PC が再起動した:** 同じコマンドをもう一度実行してください。
- **PS2 で「Build failed」と表示される:** ログを有効にして([ログの取り方](#ログの取り方)を参照)もう一度起動してください。`launcher.log` の最後の数行に原因が書かれています。
- **「Memory-card Game ID switch did not complete」と表示される(SD2PSX などの MMCE デバイス):** 初回はデバイスがメモリーカードを作成するのに時間がかかり、ランチャーは最大 1 分待ちます。それでも表示される場合は、作成が終わるのを待ってから PS2 を再起動してください。
- **「cannot write」エラーが出る、またはファイルが読み取り専用のまま戻らない:** ドライブのファイルシステムが壊れている可能性があります。Windows でドライブを右クリックし、[プロパティ] > [ツール] > [チェック] でドライブを検査してください。そのあと PC から MEGAMIX フォルダーをもう一度コピーしてください。
- **以前は問題なかった楽曲で、ピー音・長く続く高い音・プチプチという雑音が出る:** PS2 用ストレージ上のファイルが壊れている可能性が高いです。PC から MEGAMIX フォルダーをもう一度コピーしてください。`--out` フォルダーや MEGAMIX フォルダーをそのドライブからコピーして使っていた場合は、`--out` フォルダーを削除してインポートし直してください。

OMNIMIX の不具合は[このプロジェクトの Issues ページ](https://github.com/sniper257/empress-omnimix/issues)に報告してください。MEGAMIX フォルダーの `launcher.log` と曲名を添えてください。

### ログの取り方

MEGAMIX と同じく、ランチャーはログが有効なときだけ `launcher.log` を書き出します。有効にするには、MEGAMIX フォルダーに `debug.cfg` という名前のテキストファイルを作り、次の内容を書いてから一度起動してください:

```
debug 1
launcherlog 1
inputlog 0
```

終わったら `debug 1` を `debug 0` に変えるか、ファイルを削除してください。ログが有効な間はランチャーが準備済みのビルドを使わないため、起動に時間がかかります。

## ソースからのビルド

リリースは Linux x86-64 上で、Python 3.13 以降、Docker、zstd を使ってビルドします:

```sh
docker pull ps2dev/ps2dev@sha256:5476fdfbf34d35eb644fde0a6f6533fb554a4a8171ce53dad7cd1df6077dfb05
python ci/build_builder.py --work-dir /tmp/omnimix-build --output dist/omnimix.zip
```

ビルドのたびに新しい `--work-dir` を指定してください。ネットワークなしでビルドするには `--offline --dependencies /path/to/dependencies` を付けます。

## クレジット

- [EMPRESS MEGAMIX](https://github.com/marysiamzawka/empress-megamix) — このプロジェクトの土台
- DragonMinded による [bemaniutils](https://github.com/DragonMinded/bemaniutils) — アーケードのアーカイブの読み込みとアニメーションレイヤーの描画に使用(パブリックドメイン)
- RetroGamerMatsu による [PS2 IIDX ReMOD Patcher](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher)
- saboten731 による [EMPRESS MEGAMIX Fix Patcher](https://github.com/saboten731/empress-megamix-fix-patcher) (v1.2-rc) — 6 つの修正を組み込んでいます

ライセンスについては [NOTICE.txt](NOTICE.txt) と [LICENSE](LICENSE) を参照してください。
