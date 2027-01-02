# EMPRESS OMNIMIX

[English](README.md) | [日本語](README.ja.md) | **한국어**

OMNIMIX는 아케이드 IIDX 곡을 실제 PS2에서 플레이할 수 있게 해 주는 프로젝트입니다. PS2판이 나오지 않은 아케이드 버전들의
곡을 [EMPRESS MEGAMIX](https://github.com/marysiamzawka/empress-megamix) 빌드에 추가합니다. 키음, 채보, 곡 제목 이미지,
배경 영상도 함께 추가됩니다. LEGGENDARIA 채보는 BLACK ANOTHER로 플레이할 수 있습니다. 아케이드의 노트 스킨과 판정 스킨도
추가됩니다.

## 시작하기

**먼저 정상적으로 작동하는 EMPRESS MEGAMIX가 필요합니다.** OMNIMIX는 게임을 처음부터 만들지 않습니다. 원래 프로젝트로 이미
만든 MEGAMIX 폴더에 아케이드 곡을 추가합니다. 아직 없다면:

1. [MEGAMIX 가이드](https://github.com/marysiamzawka/empress-megamix/blob/main/docs/guide-ko.md)와
   [최신 MEGAMIX 릴리스](https://github.com/marysiamzawka/empress-megamix/releases/latest)로 만듭니다.
2. PS2에서 부팅되는지 확인합니다.
3. 이 페이지로 돌아옵니다.

직접 소유한 EMPRESS 디스크와 직접 소유한 아케이드 데이터도 필요합니다. 둘 다 여기에는 포함되어 있지 않습니다.

> [!NOTE]
> OMNIMIX는 비공식 팬 프로젝트입니다. KONAMI, BEMANI, EMPRESS MEGAMIX나 ReMOD의 제작자와 관련이 없으며 승인을 받지도
> 않았습니다. OMNIMIX 버그를 그쪽에 보고하지 말아 주세요.

> [!WARNING]
> **이 프로젝트는 전부 "바이브 코딩"으로 만들어졌습니다.** 코드는 AI(Claude)가 작성했고, 사람이 방향을 잡고 실제 PS2에서
> 직접 테스트했습니다. 다듬어지지 않은 부분이 있을 수 있으니, 가져오기 전에 MEGAMIX 폴더를 백업해 주세요. 사용에 따른
> 책임은 본인에게 있습니다.

## 기능

- PS2판 이후 모든 아케이드 버전의 곡(키음과 배경음 포함)
- BEGINNER 채보와 LEGGENDARIA 채보(LEGGENDARIA는 BLACK ANOTHER로 플레이)
- 곡 제목, 아티스트, 장르 이미지
- 곡 선택 휠의 곡 제목을 해당 곡의 스타일 색으로 표시 (PS2판·아케이드판 모든 스타일, EMPRESS 곡은 원래 색 그대로). 빌더의 '곡 제목 색...'에서 끄거나, 색을 입힐 스타일과 그 색을 고를 수 있습니다
- 아케이드 레인 커버(SUDDEN+ / LIFT): 런처 스킨 설정의 'Lane cover'에서 선택
- 배경 영상(아케이드에서 영상 위에 겹쳐 그리는 애니메이션 레이어 포함)
- 아케이드 노트 스킨과 판정 스킨(MEGAMIX의 스킨 옵션에서 선택)
- 롱노트: 누르고 있는 동안 판정선에서 아케이드의 빛이 반복되고(CN / BSS용과 HCN / HBSS용), 그 판정이 계속 깜박입니다
- 아케이드 폭발 이펙트(아케이드 이름으로. EMPRESS에도 있는 것은 (AC) 표시): 런처 Skin settings의 **Explosion**에서 고르면
  "in-game setting"으로 되돌릴 때까지 두 플레이어 모두 게임 내 설정보다 우선합니다
- 아케이드 폴더 보이스: 모든 스타일 폴더가 열릴 때 이름을 읽어 줍니다. 런처의 **Folder voices** 설정으로 모든 폴더(스타일·
  레벨·알파벳·DJ 레벨·클리어 램프 등)를 아케이드의 두 내레이터(ARCADE 1 / ARCADE 2) 중 하나로 바꿀 수도 있습니다.
- 아케이드 메뉴 BGM을 선곡 화면에: Builder의 **선곡 BGM 루프...**에서 루프(선곡·시즌·이벤트·BPL·STEP UP 등, ▶로 미리 듣기)를
  고르고, 런처 Skin settings의 **Select music**에서 바꿉니다. 「아케이드 폴더 추가」로
  다른 버전의 루프도 쓸 수 있고(곡은 가져오지 않음), 저장하면 변환합니다. 결정 징글이 있는 루프는 모드나 곡을 고를 때 EMPRESS의 결정음 대신 그것이 울리고, 없는
  것은 EMPRESS의 결정음 그대로입니다.
- 나중에 아케이드에서 부활한 CS 전용곡(DOMINION, quell, GOLDEN CROSS 등)은 한 번만 표시됩니다. Builder의 **AC에서 부활한
  CS 곡**에서 CS 버전과 AC 버전 중 고릅니다(가지고 있는 파일의 곡명과 일치하는 채보로 판정)
- 선곡 화면 미리듣기: 곡에 0.5초 머무르면 아케이드 미리듣기가 한 번 나오고 선곡 BGM으로 돌아갑니다. 가져온 곡과 아케이드 데이터에도 있는 CS 곡이
  대상입니다(Builder의 **선곡 미리듣기**, 약 1.5 GB. 용량을 아끼려면 해제하세요)
- 난이도마다 키음이 다른 곡도 각 채보에서 올바른 소리가 납니다
- 가져온 곡에서도 자기 최고 기록 그래프와 득점률이 표시됩니다
- OMNIMIX 빌더: 모든 단계를 한 창에서(영어·일본어·한국어)
- [ReMOD](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher) 지원(강력 추천)

## 준비물

- PC에 있는 **만들어 둔 EMPRESS MEGAMIX 폴더**(위 참조). 넣고 싶은 CS판 디스크는 미리 추가해 두세요.
- **EMPRESS ISO**(MEGAMIX를 만들 때 사용한 것과 같은 것).
- **아케이드 IIDX 데이터**: 게임 폴더나 그 안의 `contents` 폴더. `contents`에는 `data`가 들어 있고, omnimix라면 `data_mods`도 들어 있습니다.
- **[Python](https://www.python.org/downloads/) 3.10 이상.** Linux나 macOS에서는 이 가이드의 `py`를 모두 `python3`으로
  바꿔서 입력하세요.
- **[ffmpeg](https://ffmpeg.org/download.html)**. 터미널에서 `ffmpeg`를 입력했을 때 실행되도록 설치해 두세요.
- **디스크 여유 공간**: 변환된 곡은 PC와 PS2용 저장 장치 모두에서 많은 공간을 차지합니다. 시작하기 전에 여유 공간을
  확인하세요.
- **PS2용 저장 장치**: **exFAT** 또는 **FAT32**로 포맷한 USB 드라이브 또는 MMCE 장치(SD2PSX 등). 전체 곡을 넣으려면 **128GB**
  이상의 SD 카드나 USB 드라이브를 쓰세요.

곡 변환은 PC에 따라 오래 걸릴 수 있습니다. Ctrl+C로 언제든지 멈출 수 있습니다. 같은 명령을 다시 실행하면 멈춘 곳부터
이어서 진행합니다.

## 1. OMNIMIX 다운로드

[최신 OMNIMIX 릴리스](https://github.com/sniper257/empress-omnimix/releases/latest)에서 `omnimix.zip`을 다운로드합니다.
새로 만든 전용 폴더(예: `D:\omnimix`)에 압축을 풉니다. 파일은 한곳에 모아 두세요. 이 가이드의 모든 명령은 그 폴더에서
실행합니다.

그 폴더에서 터미널을 엽니다(파일 탐색기 주소 표시줄에 `cmd`를 입력하고 Enter). 그런 다음 가져오기에 필요한 Python
패키지를 설치합니다:

```
py -m pip install -r requirements-arcade.txt
```

나중에 OMNIMIX를 업데이트할 때는 새 릴리스를 새 폴더에 압축 해제하고 그 폴더를 사용하세요.

## 쉬운 방법: OMNIMIX 빌더

그 폴더의 `OMNIMIX Builder.pyw`가 이 페이지의 모든 작업을 창 하나에서 처리합니다. 더블클릭해서 실행하세요. Python만
있으면 되고, 필요한 패키지와 Windows에서는 ffmpeg까지 스스로 설치합니다.

- **전체 설치:** ISO에서 플레이할 수 있는 폴더까지 한 번에 진행합니다. 새 폴더와 EMPRESS ISO, 있다면 아케이드 `contents`
  폴더와 ReMOD zip을 고르세요. EMPRESS ISO와 같은 곳에 있는 지원 PS2 디스크는 자동으로 찾습니다.
- **업데이트:** 다운로드 폴더의 새 `omnimix.zip`을 스스로 찾아 빌더, MEGAMIX 폴더 순서로 업데이트합니다.
- **곡 추가:** 더 최신 아케이드 게임이나 PS2 디스크에서 가져옵니다. 이 릴리스가 모르는 최신 게임이면 곡 폴더 이름을 정할 수 있습니다.
  **아케이드 곡**에서 모든 곡, SIRIUS·Resort Anthem·Lincle의 신곡만(빌더 옆 `song-list.txt`의 번호) 고를 수 있습니다.
  전에 가져온 곡은 남습니다.
- **BGA, 스킨, 미리듣기 추가:** 이미 있는 곡에 배경 무비, 노트 스킨, 판정 스킨, 폭발, 레인 커버, 선곡 미리듣기, 메뉴 BGM, 폴더 음성을
  추가합니다. 체크한 것만 추가하고 나머지는 그대로 둡니다.
  Resort Anthem이나 Lincle 폴더를 골라 두면 그 작품까지의 곡은 당시의 곡명과 타이틀 카드를 쓰고, Resort Anthem 폴더가 있으면 동영상도 당시의 것을 씁니다.
- **설정:** 영상 모드, 스킨, 레인 커버, BGM, 곡 폴더. 곡 목록은 필요할 때만 다시 만듭니다.
- **PS2용 저장 장치에 복사:** 새 파일과 바뀐 파일만 복사합니다. 삭제하지 않으며, PS2가 저장한 설정도 바꾸지 않습니다.
- **고급:** 실행할 단계를 직접 고릅니다.

**시작**을 누르기 전에 진행할 내용과 부족한 것이 표시됩니다. 언제든 중지할 수 있고, 다음 시작에서 이어집니다.

### SIRIUS CS

빌더의 두 번째 탭은 MEGAMIX 폴더와 별도로 SIRIUS를 독립된 PS2 게임으로 만듭니다. 전용 새 폴더, EMPRESS ISO, 아케이드 `contents` 폴더,
SIRIUS 아케이드 폴더, ReMOD zip을 고르고 **시작**을 누르면 ISO 완성까지 한 번에 진행합니다. 나중에 다시 **시작**을 누르면 업데이트합니다.
폴더는 USB나 MMCE에서도 쓸 수 있습니다. 전에 만든 SIRIUS PS2 폴더는 자동으로 이 탭으로 옮겨집니다.

- **곡:** SIRIUS 폴더에는 신곡이, OLD VERSION에는 단위 인정과 엑스퍼트 코스에 필요한 옛 곡이 들어갑니다(`sirius-ps2.txt`).
  모두 아케이드 폴더에서 가져오므로 다른 디스크는 필요 없습니다. EMPRESS 곡은 처음에는 꺼져 있고, 설정에서 다시 켤 수 있습니다.
- **DVD 종류:** 아무것도 고르지 않으면 일반 DVD용(4.7 GB, 179곡)입니다. **듀얼 레이어 DVD용**(8.5 GB)은 아케이드 PARTY MODE의 나머지 109곡
  (`sirius-ps2-dl.txt`)을 더해 PARTY MODE가 마지막 곡까지 아케이드와 같은 선곡이 되고, 옛 곡은 버전별 폴더로 나뉩니다. 같은 폴더에서 바꿀 수 있습니다:
  체크를 바꾸고 시작을 누르세요. 구울 때는 ImgBurn에서 ISO가 아니라 옆에 있는 `.dvd` 파일을 여세요(두 번째 레이어의 시작 위치가 들어 있습니다).
- **해금:** 가정용 신곡 11곡과 PARALLEL ROTATION 곡은 플레이해서 해금합니다. 코드로도 열 수 있습니다. 선곡 화면에서
  단어의 각 글자로 시작하는 곡에 차례로 맞추고 SELECT를 누르세요. SIRIUS는 가정용 신곡과 PARTY MODE의 곡, ROTATION은 이벤트 곡, SNIPER는 전부(모든 곡, 플레이 프레임, 갤러리, PARTY MODE의 이벤트)를 엽니다.
  조건을 시험해 볼 때: TEST는 PS2를 다시 시작할 때까지 곡, 코스 등의 조건을 모두 한 번으로, PARTY MODE의 팬 수를 100분의 1로 줄입니다. RELOCK은 해금한 것을 모두 되돌립니다
  (스코어는 남으므로 스코어로 이미 채운 조건은 다음 곡 뒤에 다시 해금됩니다). AUTO는 다시 입력하거나 PS2를 다시 시작할 때까지 모든 곡을 자동으로 연주하고 직접 플레이한 것으로 기록합니다.
- **흑 ANOTHER:** 일부 곡에 있는 네 번째 채보입니다(단층 DVD는 23곡, 2층은 56곡). FREE에서 ANOTHER 다음 페이지에 나옵니다.
  그 곡의 ANOTHER를 클리어하면 열리고, 첫 곡이 열리면 페이지가 나타납니다. 대부분은 아케이드 폴더에 있지만 13곡은 가정용 디스크에만 있으므로,
  DJ TROOPERS와 PREMIUM BEST ISO가 있으면 EMPRESS ISO와 같은 폴더에 두세요.
- **동영상:** 옛 곡은 수록된 가정용 디스크의 ISO가 EMPRESS ISO와 같은 폴더에 있으면 그 동영상과 PS2판의 겹침 연출을 씁니다.
  **Resort Anthem 아케이드 폴더**(선택)를 고르면 SIRIUS 신곡과 나머지 곡은 당시의 동영상을, 모든 곡은 당시의 곡명과 타이틀 카드를 씁니다.
- **PARTY MODE:** 메인 메뉴의 BEGINNER 다음에 있습니다. 아케이드의 여섯 이벤트와 이야기를 혼자(1P 또는 2P 쪽) 플레이합니다. 세 곡으로 모은 팬이 목표에 이르면
  이벤트를 클리어하고 다음 이벤트가 열립니다. 들어 있지 않은 아케이드 곡은 다른 곡으로 바뀝니다. 마지막 이벤트는 모든 모드에 한 곡을, 각 이벤트는 GALLERY 그림을 엽니다.
  플레이 화면은 아케이드의 무대와 전용 게이지이며, 셀리카나 시로가 판정에 반응합니다. 레인은 항상 좁은 쪽이고 스코어 그래프는 나오지 않습니다.
- **그림:** GALLERY에는 SIRIUS 그림 50장이 있고, 그림 내용에 맞는 조건으로 열립니다. **SIRIUS 갤러리 48번에 넣을 내 그림**으로 48번에 원하는 PNG를 넣을 수 있습니다.
  **INFINITAS 로고**(배경이 투명한 PNG)를 고르면 가정용 신곡 11곡의 곡명 위에 표시됩니다. 고르지 않으면 SIRIUS 로고입니다. Resort Anthem의 2곡에는 그 게임의 로고가 붙습니다.
  **PARTY MODE에 넣을 내 캐릭터 그림**에서는 이벤트 4 이야기에 쓸 `iroha.png`(228 x 434)와 `lilina.png`(160 x 442)가 든 폴더를 고를 수 있습니다. 표정마다 다른 그림은
  `iroha_` 또는 `lilina_` 뒤에 `kihon`, `kitanaimono`, `sekimen`, `sugasuga1`, `sugasuga2`, `utagai`, `uwa`, `nannya`(이로하), `nani`(리리나)를 붙인 이름으로 넣습니다.
- **ISO:** 디스크 한 장짜리 ISO(실제 게임에 없는 번호 SLPM-57317)를 만들며,
  런처 없이 바로 게임이 시작됩니다. ReMOD, SIRIUS 프레임, 기존 LIFT가 들어 있습니다. 불러오는 동안 START를 누르고 있으면 해상도
  (480i, 480p, 448라인 480p)를 고르고 USB 컨트롤러를 설정하고(처음에는 PS2 패드로) ACCURACY MODE를 켤 수 있습니다. 모두 메모리 카드에 남습니다. PCSX2와 복사 디스크를 실행할 수 있는 PS2
  (FreeDVDBoot, MechaPwn, 모드칩)에서 플레이할 수 있습니다. 가지고 있는 게임의 데이터가 들어 있으니 배포하지 마세요.
- **ACCURACY MODE:** 같은 START 화면의 폴더이며, 켜져 있는 동안 램프가 들어옵니다. 그 작품의 PS2판이 나왔다면 이랬을 모습이 됩니다.
  HAZARD 등 EMPRESS에 있는 것과 그 아케이드에서 더해진 것만 남고,
  플로팅 하이스피드, R-RANDOM, EX-HARD, ASSIST EASY, ReMOD 옵션 화면, 레인 밝기, 빔 길이, 노트 종류, 결과 화면의 FAST / SLOW가 없어지고
  EX-HARD 클리어는 HARD CLEAR로 표시됩니다. 골라 둔 것은 기본 옵션(EX-HARD는 HARD, R-RANDOM은 RANDOM)으로 작동하고, 끄면 그대로 돌아옵니다.
  새 HARD CLEAR가 EX-HARD CLEAR를 지우는 일은 없습니다. RESORT ANTHEM CS와 LINCLE CS에도 각 아케이드에 맞게 들어 있습니다. LINCLE에는 EX-HARD와 노트 종류가 남습니다.

### RESORT ANTHEM CS

세 번째 탭은 같은 방식으로 Resort Anthem을 독립된 PS2 게임으로 만듭니다. 전용 새 폴더, EMPRESS ISO, 아케이드 `contents` 폴더,
Resort Anthem 아케이드 폴더, ReMOD zip을 고르고 **시작**을 누르면 ISO 완성까지 한 번에 진행합니다. 나중에 다시 **시작**을 누르면 업데이트합니다.
폴더, 설정, ISO, 세이브는 따로 있으며 SIRIUS CS의 것은 건드리지 않습니다. 곡은 새 아케이드 게임(IIDX 28 이후)에서, 메뉴, 소리, 동영상, 곡명은
Resort Anthem 폴더에서 가져옵니다. 두 폴더를 바꿔 고르면 화면에서 알려 줍니다.

- **곡:** Resort Anthem 폴더에는 신곡이, OLD VERSION에는 코스에 필요한 옛 곡이 들어갑니다(`resort-ps2.txt`). 채보와 레벨은 새 아케이드 데이터 그대로입니다.
  EMPRESS 곡은 처음에 꺼져 있으며 설정에서 다시 켤 수 있습니다.
- **DVD 종류:** 체크하지 않으면 일반 DVD(4.7 GB, 184곡)용입니다. **듀얼 레이어 DVD**(8.5 GB)용으로 하면 아케이드 STORY의 다섯 레벨에서 고루 고른 66곡
  (`resort-ps2-dl.txt`)이 더해져 모두 250곡이 되고 옛 곡은 버전별 폴더로 나뉩니다. 구울 때는 ImgBurn에서 ISO가 아니라 옆에 있는 `.dvd` 파일을 여세요.
- **해금:** 29곡은 플레이로 해금합니다. 두 투어의 곡은 AA 두 곡마다 한 곡씩 열리고, 두 곡은 STORY에서, 세 곡은 EXTRA STAGE에서 얻습니다. 가정용 추가곡 11곡에는
  각각 다른 조건이 있습니다. SIRIUS CS처럼 코드도 쓸 수 있습니다: RESORT, TRAVEL, ANTHEM, TEST, RELOCK. AUTO 대신 DEMO를 씁니다.
- **ISO:** 디스크 한 장짜리 ISO(실제 게임에 없는 번호 SLPM-57318)이며, ReMOD가 들어 있고 런처 없이 바로 게임이 시작됩니다. 불러오는 동안 START를 누르고 있으면
  SIRIUS CS와 같은 설정을 할 수 있습니다. PCSX2와 복사 디스크를 실행할 수 있는 PS2에서 플레이할 수 있습니다. 가지고 있는 게임의 데이터가 들어 있으니 배포하지 마세요.

### LINCLE CS

네 번째 탭은 Lincle을 독립된 PS2 게임으로 만듭니다. 전용 새 폴더, EMPRESS ISO, 아케이드 `contents` 폴더, Lincle 아케이드 폴더, ReMOD zip을 고르세요.
폴더, 설정, ISO, 세이브는 따로 있습니다. 곡은 새 아케이드 게임(IIDX 28 이후)에서, 메뉴, 소리, 동영상, 곡명은 Lincle 폴더에서 가져옵니다.

- **곡:** Lincle 폴더에는 신곡이, OLD VERSION에는 코스에 필요한 옛 곡이 들어갑니다(`lincle-ps2.txt`). 채보와 레벨은 새 아케이드 데이터 그대로입니다.
  EMPRESS 곡은 처음에 꺼져 있으며 설정에서 다시 켤 수 있습니다.
- **DVD 종류:** 체크하지 않으면 일반 DVD(4.7 GB, 189곡)용입니다. **듀얼 레이어 DVD**(8.5 GB)용으로 하면 STEP UP의 61곡(`lincle-ps2-dl.txt`)이 더해져
  모두 250곡이 되고 옛 곡은 버전별 폴더로 나뉩니다. 구울 때는 ImgBurn에서 ISO가 아니라 옆에 있는 `.dvd` 파일을 여세요.
- **STEP UP:** 4월부터 3월까지 이어지는 아케이드의 길을 혼자서 나아갑니다. 다섯 레벨에 달마다 곡이 있고, 세 곡을 클리어할 때마다 한 칸 나아갑니다.
  설치되지 않은 곡은 비슷한 난이도의 다른 곡이 대신합니다.
- **LINCLE KINGDOM:** 1인 STANDARD는 왕국의 지도에서 시작합니다. 곡을 클리어하면 적을 쓰러뜨려 경험치를 얻고, 세 곡과 EXTRA STAGE에 공통점이 있으면
  보스의 조각을 얻습니다. 쓰러뜨린 보스의 곡은 모든 폴더에서 플레이할 수 있습니다.
- **DELLAR SHOP:** CUSTOMIZE에서 큐프로의 옷을 갈아입히고, 곡을 클리어하면 받는 DELLAR로 물건을 삽니다. 파츠 가격은 아케이드 공식 사이트와 같습니다. 먼저 곡이나
  보스가 필요한 것도 있고, STEP UP의 파츠는 STEP UP에서만 얻습니다. ITEMS에는 왕국의 목걸이(DELLAR 증가), 반지(경험치 증가), 부적(보스에게 필요한 DJ LEVEL 완화)이
  있으며 레벨 순서대로 삽니다. 레인 커버부터 보이스까지 CUSTOMIZE의 다른 항목도 여기서 사며, 사기 전에는
  CUSTOMIZE에 ?로 표시됩니다. 프레임 두 개와 보이스 두 개는 플레이로도 얻습니다. 상점이 생기기 전에 골라 둔 것은 그대로 쓸 수 있습니다. 일부러 넣지 않은 파츠가 두 개 있으며 그 자리는 비어 있습니다. **큐프로에 쓸 내 그림**에 직접 그린 그림을 고르면 그 자리에 들어갑니다.
- **해금:** 22곡은 플레이로 해금합니다: 보스 9곡, 왕국의 레벨 10곡, EXTRA STAGE 2곡, 의상 1곡. 플레이 프레임 두 개는 보스에게서, 내레이터 두 명은 풀 콤보로 얻습니다.
  SIRIUS CS처럼 코드도 쓸 수 있습니다: LINCLE은 STEP UP의 모든 달, KINGDOM은 왕국의 곡과 두 번째 지도, QPRO는 전부, TEST, RELOCK(DELLAR와 산 파츠는 남습니다). AUTO 대신 DEMO를 씁니다.
- **동영상:** **Resort Anthem 아케이드 폴더**(없어도 됨)를 고르면 옛 곡에 당시의 동영상이 붙습니다.
- **ISO:** 디스크 한 장짜리 ISO(실제 게임에 없는 번호 SLPM-57319)이며, ReMOD가 들어 있고 런처 없이 바로 게임이 시작됩니다. 불러오는 동안 START를 누르고 있으면
  SIRIUS CS와 같은 설정을 할 수 있습니다. PCSX2와 복사 디스크를 실행할 수 있는 PS2에서 플레이할 수 있습니다. 가지고 있는 게임의 데이터가 들어 있으니 배포하지 마세요.

## 2. MEGAMIX를 OMNIMIX로 업데이트

아케이드 곡에는 OMNIMIX 런처가 필요합니다. 같은 터미널에서 다음을 실행합니다:

```
py megamix.py update "D:\ISOs\EMPRESS DVD1.iso" "D:\MEGAMIX"
```

경로는 자신의 환경에 맞게 바꾸세요(먼저 EMPRESS ISO, 다음에 MEGAMIX 폴더). 곡, 설정, 세이브 데이터는 그대로 유지됩니다.

## 3. 아케이드 곡 가져오기

같은 터미널에서 다음을 실행합니다:

```
py arcade_import.py "E:\arcade\contents" "D:\MEGAMIX" --out "D:\arcade-batch"
```

- 첫 번째 경로는 아케이드 `contents` 폴더, 두 번째는 MEGAMIX 폴더입니다.
- `--out`은 변환된 곡과 작업 파일을 보관하는 곳입니다. **항상 지정하고, MEGAMIX 폴더 밖의 PC 경로로 하세요.** 멈춘
  작업을 이어서 할 수 있고, 나중에 다시 설치할 때 곡을 다시 변환하지 않고 복사만 하면 됩니다.
- 일부 버전만 가져오려면 `--style`에 버전 번호를 붙입니다(예: `--style 20-25`). 가져오기는 버전 17부터 시작합니다.
- 아케이드 데이터에 도구가 모르는 새 버전이 있으면, 변환하기 전에 각 버전의 이름을 물어봅니다.
- 그 이전 버전은 MEGAMIX 자체에서 다룹니다. 그 곡들을 추가하려면 해당 PS2판 디스크로 MEGAMIX를 만드세요. 아케이드 곡이
  그 버전들의 폴더에 섞이지는 않습니다.

명령 하나로 다음 순서대로 모두 처리합니다:

1. 곡을 변환하고 MEGAMIX 폴더에 설치
2. 아케이드 노트 스킨·판정 스킨·폭발 이펙트 추가
3. 아케이드 폴더 보이스와 선곡 BGM 추가
4. 배경 영상 만들기

애니메이션 레이어가 있는 영상은 만드는 데 가장 오래 걸립니다. 빨리 플레이하고 싶다면 처음에는 `--skip-movies`를 붙여서
실행하세요. 나중에 같은 명령을 `--skip-movies` 없이 실행하면 영상이 만들어집니다. 이미 만든 영상은 그대로 유지됩니다.

일부 곡은 메시지와 함께 건너뜁니다. 예를 들어 소리 데이터가 PS2의 사운드 메모리에 들어가지 않는 곡입니다. 나머지 작업은
계속 진행됩니다. `--out` 폴더의 `batch.json`에 모든 곡과 그 결과가 기록됩니다.

새 버전 등 나중에 곡을 추가할 때는 같은 명령을 다시 실행하세요. 이미 처리된 곡은 건너뜁니다.

## ReMOD(강력 추천)

RetroGamerMatsu의 [ReMOD](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher)는 이후 아케이드 버전의 옵션을
추가합니다(LIFT, R-RANDOM, EX-HARD, ASSIST EASY와 FAST/SLOW, 플로팅 하이스피드 등의 세부 옵션). OMNIMIX가 부팅할 때
ReMOD의 EMPRESS용 PCSX2 패치를 직접 적용하므로, 실제 PS2에서도 ReMOD를 사용할 수 있습니다.

1. [ReMOD v0.5.2](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher/releases/tag/v0.5.2)에서 **`PS2_IIDX_ReMOD_pnach_PCSX2.zip`**을 다운로드합니다. OMNIMIX는 v0.5.2용입니다.
   ReMOD의 EMPRESS MEGAMIX용 다운로드(`MEGAMIX/mods`에 넣는 `remod` 폴더)는 원래 MEGAMIX용이라 OMNIMIX에서는
   작동하지 않습니다. 런처는 그것을 로드하지 않고 그렇다고 알려 줍니다. 실제 PS2에서도 PCSX2용 pnach를 사용하세요.
2. MEGAMIX 폴더 안에 `remod`라는 이름의 폴더를 만듭니다.
3. zip의 `PS2 IIDX ReMOD pnach (PCSX2)` 폴더를 열고, **`SLPM-55221_44111A43.pnach`**(EMPRESS용 패치)를 이름을 바꾸지 않고
   `remod` 폴더에 복사합니다. 전체 경로는 `MEGAMIX\remod\SLPM-55221_44111A43.pnach`입니다.

**EMPRESS ISO에 ReMOD 패치를 적용하지 마세요.** OMNIMIX에는 수정하지 않은 ISO가 필요합니다. 패치는 OMNIMIX가 직접
적용합니다.

켜야 할 설정은 없습니다. 패치가 있으면 런처는 부팅할 때마다 다음 세 가지를 합니다:

- 패치 적용
- 메인 메뉴에 **Gauge auto shift** 옵션 표시
- ReMOD가 대체하는 기능에 대해 MEGAMIX 자체 기능 숨기기

플레이 중에는 SELECT로 플로팅 하이스피드와 클래식 하이스피드를 전환할 수 있습니다(ReMOD 자체 기능).

ReMOD 사용을 그만두려면 `remod` 폴더를 삭제하세요.

ReMOD가 로드되지 않는 것 같으면 `launcher.log`를 확인하세요([로그 남기기](#로그-남기기) 참조). `ReMOD:`로 시작하는 줄에
패치를 찾아서 적용했는지가 적혀 있습니다.

## 4. PC에서 곡 목록 캐시 만들기(강력 추천)

캐시가 없으면 PS2가 첫 부팅 때 곡 목록을 직접 만듭니다. 전체 곡을 넣었다면 1시간 이상 걸릴 수 있습니다. PC에서는 같은
작업이 몇 분이면 끝나고, PS2는 바로 시작됩니다.

같은 터미널에서 MEGAMIX 폴더를 지정합니다.

```
py megamix.py cache "D:\MEGAMIX"
```

캐시는 폴더 위치와 관계없이 쓰입니다. 나중에 USB와 MMCE의 어느 슬롯으로
옮기거나 이름을 바꿔도 캐시를 다시 만들 필요가 없습니다.

곡이나 스킨을 가져왔을 때, OMNIMIX를 업데이트했을 때, ReMOD를 추가하거나 지웠을 때, 프레임을
바꿨을 때는 캐시를 다시 만드세요. 노트 스킨·판정 스킨·영상 모드·자동 저장·폴더 보이스·선곡 BGM·레인 밝기 같은 다른 설정은 캐시를 다시 만들 필요가 없습니다. PS2에서 설정을 바꿨다면
먼저 그 `launcher.cfg`를 PC 폴더로 복사하세요. 캐시를 쓸 PS2에서는 로그를 꺼 두세요(`debug.cfg`의 `debug 0`).

## 5. PS2용 저장 장치에 복사

작업은 PC에 있는 사본으로 합니다. 그런 다음 MEGAMIX 폴더 전체를 USB 드라이브나 MMCE 장치에 복사하세요. 드라이브를
뽑기 전에 Windows에서 **꺼내기**를 하세요.

PC의 MEGAMIX 폴더는 원본으로 보관해 두세요. PS2용 저장 장치에 문제가 생기면 다시 복사하기만 하면 됩니다. `--out` 없이
가져오기를 실행했다면 MEGAMIX 안에 `arcade-batch` 폴더가 생깁니다. 이 폴더는 게임에서 사용하지 않고 용량이 매우 크므로
PS2용 저장 장치에는 복사하지 마세요.

## 6. 플레이

MEGAMIX와 마찬가지로 홈브류 런처에서 `MEGAMIX.ELF`를 실행합니다. 4단계의 캐시가 있으면 바로 시작됩니다. 캐시가
없으면 곡을 추가한 뒤 첫 부팅에서 곡 목록을 만들기 때문에 오래 걸릴 수 있습니다. 그 이후 부팅은 빠릅니다.

**곡 목록을 만드는 동안 PS2 전원을 끄지 마세요.** 이 단계에서 런처가 저장 장치에 쓰기를 합니다. 전원을 끊으면 드라이브의
파일 시스템이 손상될 수 있습니다.

## 알려진 문제

- PS2 메모리 제한 때문에 로딩 중에 멈추는 곡이 있을 수 있습니다.
- 일부 배경 영상이 음악과 약간 어긋나서 재생될 수 있습니다.
- 전체 곡을 넣으면 곡 목록 스크롤이 느려질 수 있습니다.
- 몇몇 곡은 PS2의 사운드 메모리에 들어가지 않아 가져오기 중에 건너뜁니다.

## 문제 해결

- **폴더가 없거나 잘못되었다고 나올 때:** `arcade_import.py`에 지정한 두 경로를 확인하세요. 첫 번째는 `data`가 들어 있는
  폴더, 두 번째는 MEGAMIX 폴더(`EMPRESS` 폴더가 들어 있음)여야 합니다.
- **`ffmpeg`를 찾을 수 없을 때:** 설치한 다음, PATH가 반영되도록 새 터미널을 여세요.
- **가져오기가 멈췄거나 PC가 다시 시작되었을 때:** 같은 명령을 다시 실행하세요.
- **PS2에서 "Build failed"가 나올 때:** 로그를 켜고([로그 남기기](#로그-남기기) 참조) 다시 부팅하세요. `launcher.log`의
  마지막 몇 줄에 원인이 적혀 있습니다.
- **"Memory-card Game ID switch did not complete"가 나올 때(SD2PSX 등 MMCE 장치):** 처음에는 장치가 메모리 카드를 만들며,
  런처는 최대 1분까지 기다립니다. 그래도 이 메시지가 나오면 장치가 끝날 때까지 기다린 뒤 PS2를 다시 시작하세요.
- **"cannot write" 오류가 나거나, 파일이 읽기 전용에서 풀리지 않을 때:** 드라이브의 파일 시스템이 손상되었을 수 있습니다.
  Windows에서 드라이브를 마우스 오른쪽 버튼으로 클릭하고 [속성] > [도구] > [검사]로 드라이브를 검사하세요. 그런 다음 PC에서
  MEGAMIX 폴더를 다시 복사하세요.
- **전에는 괜찮던 곡에서 삑 소리, 길게 이어지는 높은 음, 지직거리는 잡음이 날 때:** PS2용 저장 장치의 파일이 손상되었을
  가능성이 높습니다. PC에서 MEGAMIX 폴더를 다시 복사하세요. `--out` 폴더나 MEGAMIX 폴더를 그 드라이브에서 복사해 와서
  쓰고 있었다면, `--out` 폴더를 삭제하고 다시 가져오세요.

OMNIMIX 버그는 [이 프로젝트의 Issues 페이지](https://github.com/sniper257/empress-omnimix/issues)에 보고해 주세요.
MEGAMIX 폴더의 `launcher.log`와 곡 이름을 함께 첨부해 주세요.

### 로그 남기기

MEGAMIX와 마찬가지로 런처는 로그가 켜져 있을 때만 `launcher.log`를 기록합니다. 로그를 켜려면 MEGAMIX 폴더에 `debug.cfg`라는
텍스트 파일을 만들어 다음 내용을 넣고 한 번 부팅하세요:

```
debug 1
launcherlog 1
inputlog 0
```

끝나면 `debug 1`을 `debug 0`으로 바꾸거나 파일을 삭제하세요. 로그가 켜져 있는 동안에는 런처가 미리 준비된 빌드를 사용하지
않으므로 부팅이 더 오래 걸립니다.

## 소스에서 빌드하기

릴리스는 Linux x86-64에서 Python 3.13 이상, Docker, zstd로 빌드합니다:

```sh
docker pull ps2dev/ps2dev@sha256:5476fdfbf34d35eb644fde0a6f6533fb554a4a8171ce53dad7cd1df6077dfb05
python ci/build_builder.py --work-dir /tmp/omnimix-build --output dist/omnimix.zip
```

빌드할 때마다 새 `--work-dir`을 지정하세요. 네트워크 없이 빌드하려면 `--offline --dependencies /path/to/dependencies`를
붙이세요.

## 크레딧

- [EMPRESS MEGAMIX](https://github.com/marysiamzawka/empress-megamix) — 이 프로젝트의 기반
- DragonMinded의 [bemaniutils](https://github.com/DragonMinded/bemaniutils) — 아케이드 아카이브 읽기와 애니메이션 레이어
  그리기에 사용(퍼블릭 도메인)
- RetroGamerMatsu의 [PS2 IIDX ReMOD Patcher](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher)
- saboten731의 [EMPRESS MEGAMIX Fix Patcher](https://github.com/saboten731/empress-megamix-fix-patcher) (v1.3-rc) — 수정 01~06, 09가
  포함되어 있습니다

라이선스는 [NOTICE.txt](NOTICE.txt)와 [LICENSE](LICENSE)를 참조하세요.
