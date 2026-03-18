# Claude Status Tray

Monitors Claude service status in your system tray with instant alerts.

## 기능

| 기능 | 설명 |
|------|------|
| 🟢🟡🔴 트레이 아이콘 | 상태에 따라 초록/노랑/빨강으로 색상 변경 |
| 🔔 시스템 알림 | 장애 발생·복구 시 OS 네이티브 알림 |
| 📋 트레이 메뉴 | 컴포넌트별 상태, 진행 중 장애 목록 표시 |
| 🔄 수동 새로고침 | 메뉴에서 즉시 상태 확인 |
| 🌐 Status 페이지 | 클릭 한 번으로 status.claude.ai 열기 |
| ⏱️ 자동 폴링 | 60초마다 자동 갱신 |

## 아이콘 색상 의미

| 색상 | indicator | 의미 |
|------|-----------|------|
| 🟢 초록 | `none` | 모든 시스템 정상 |
| 🟡 노랑 | `minor` | 일부 서비스 장애 |
| 🔴 빨강 | `major` | 주요 서비스 장애 |
| 🟣 진빨강 | `critical` | 심각한 서비스 장애 |
| ⚫ 회색 | `unknown` | 상태 확인 중 / 오류 |

---

## 요구사항

- **Python 3.8 이상** (`python3 --version` 으로 확인)
- `pip` 패키지 관리자
- 인터넷 연결 (`status.claude.ai` 접근 가능해야 함)
  - 회사 네트워크나 프록시 환경에서는 해당 도메인이 차단되지 않았는지 확인

---

## 설치 및 실행

### macOS / Linux

#### 1단계: 실행 권한 부여

`.sh` 파일은 다운로드 후 반드시 실행 권한을 먼저 부여해야 합니다.

```bash
chmod +x install_mac_linux.sh
```

> **왜 필요한가요?**  
> macOS/Linux에서 다운로드된 쉘 스크립트는 기본적으로 실행 권한이 없습니다.  
> `chmod +x` 없이 실행하면 `Permission denied` 오류가 발생합니다.

#### 2단계: 설치 (패키지 설치 + 자동 시작 등록)

```bash
./install_mac_linux.sh
```

설치 스크립트가 자동으로 처리하는 것들:
- 의존 패키지 설치 (`pystray`, `pillow`, `plyer`, `requests`)
- macOS: LaunchAgent 등록 → 로그인 시 자동 시작
- Linux: systemd user 서비스 등록 → 로그인 시 자동 시작
- 앱 즉시 실행

#### 수동 실행 (설치 없이 바로 테스트)

```bash
# 패키지만 먼저 설치
pip3 install pystray pillow plyer requests

# 백그라운드로 실행
python3 claude_tray.py &
```

#### macOS 알림 권한

처음 실행 시 macOS가 알림 권한을 요청합니다.  
**시스템 설정 → 알림 → Python** (또는 터미널 앱)에서 알림을 허용해 주세요.  
허용하지 않으면 앱은 정상 동작하지만 시스템 알림은 표시되지 않습니다.

---

### Windows

#### 설치 (패키지 설치 + 자동 시작 등록)

파일 탐색기에서 `install_windows.bat`을 **더블클릭**하거나, cmd에서:

```bat
install_windows.bat
```

> **주의:** UAC(사용자 계정 컨트롤) 팝업이 뜨지 않더라도 정상입니다.  
> 자동 시작은 레지스트리 `HKCU` (현재 사용자) 에만 등록되므로 관리자 권한 불필요.

#### 수동 실행

```bat
:: 콘솔 창이 함께 뜨는 일반 실행
python claude_tray.py

:: 콘솔 창 없이 백그라운드 실행 (권장)
pythonw claude_tray.py
```

> **`python` vs `pythonw` 차이**  
> `python`으로 실행하면 검은 콘솔 창이 함께 열립니다.  
> `pythonw`는 Python Windows 전용 실행 파일로, 콘솔 창 없이 트레이만 조용히 실행됩니다.  
> 트레이 앱 특성상 `pythonw` 사용을 권장합니다.

#### Windows 알림

Windows 10/11의 **집중 지원(Focus Assist)** 또는 **방해 금지** 모드가 켜져 있으면 알림이 표시되지 않을 수 있습니다.

---

## 설정 변경

`claude_tray.py` 상단의 설정값을 수정하세요:

```python
POLL_SEC  = 60    # 폴링 주기 (초), 너무 낮추면 API 부하 발생 가능
ICON_SIZE = 64    # 트레이 아이콘 크기 (픽셀)
```

---

## 자동 시작 해제

### macOS

```bash
launchctl unload ~/Library/LaunchAgents/com.claude.statustray.plist
rm ~/Library/LaunchAgents/com.claude.statustray.plist
```

### Linux

```bash
systemctl --user disable --now claude-status-tray.service
rm ~/.config/systemd/user/claude-status-tray.service
```

### Windows

```bat
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v ClaudeStatusTray /f
```

---

## 로그 확인

앱 실행 중 오류가 있으면 같은 폴더의 로그 파일을 확인하세요:

```bash
# macOS / Linux
tail -f tray.log
tail -f tray_err.log
```

Windows에서는 텍스트 편집기로 `tray.log` / `tray_err.log` 파일을 열면 됩니다.

---

## 트러블슈팅

| 증상 | 원인 | 해결 방법 |
|------|------|-----------|
| `Permission denied` | 실행 권한 없음 (macOS/Linux) | `chmod +x install_mac_linux.sh` 후 재실행 |
| 트레이 아이콘이 안 보임 | 앱이 실행되지 않았거나 숨겨진 트레이 영역에 있음 | Windows: 작업표시줄 `^` 클릭 → 숨겨진 아이콘 확인 |
| 아이콘이 계속 회색 | `status.claude.ai` 접근 불가 | 프록시/방화벽 설정 확인, `tray_err.log` 확인 |
| 시스템 알림이 안 뜸 | OS 알림 권한 미허용 | macOS: 시스템 설정 → 알림에서 허용 / Windows: 집중 지원 해제 |
| `ModuleNotFoundError` | 패키지 미설치 | `pip3 install pystray pillow plyer requests` 재실행 |
| Windows에서 콘솔 창이 뜸 | `python`으로 실행 중 | `pythonw claude_tray.py`로 변경 |

---

## 사용 기술

- [`pystray`](https://github.com/moses-palmer/pystray) — 크로스 플랫폼 시스템 트레이
- [`Pillow`](https://pillow.readthedocs.io/) — 트레이 아이콘 이미지 생성
- [`plyer`](https://github.com/kivy/plyer) — 크로스 플랫폼 시스템 알림
- [`requests`](https://docs.python-requests.org/) — HTTP 폴링
- [Statuspage API v2](https://metastatuspage.com/api) — `status.claude.ai` 데이터 소스
