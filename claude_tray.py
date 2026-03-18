#!/usr/bin/env python3
"""
Claude Status Tray App
Monitors status.claude.ai and shows status in system tray
"""

import sys
import threading
import time
import json
import webbrowser
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import pystray
from pystray import MenuItem as item

# ── 설정 ─────────────────────────────────────────────────────────────────────
API_URL     = "https://status.claude.ai/api/v2/summary.json"
STATUS_URL  = "https://status.claude.ai"
POLL_SEC    = 60        # 폴링 주기 (초)
ICON_SIZE   = 64        # 트레이 아이콘 크기

# indicator → (색상, 한국어 설명)
STATUS_MAP = {
    "none":     ("#22c55e", "✅ 모든 시스템 정상"),       # green
    "minor":    ("#f59e0b", "⚠️  일부 서비스 장애"),      # amber
    "major":    ("#ef4444", "🔴 주요 서비스 장애"),        # red
    "critical": ("#991b1b", "🚨 심각한 서비스 장애"),      # dark red
    "unknown":  ("#6b7280", "❓ 상태 확인 중..."),         # gray
}

# component status → 한국어
COMP_STATUS_KO = {
    "operational":          "정상",
    "degraded_performance": "성능 저하",
    "partial_outage":       "부분 장애",
    "major_outage":         "주요 장애",
    "under_maintenance":    "점검 중",
}

# ── 전역 상태 ─────────────────────────────────────────────────────────────────
state = {
    "indicator":   "unknown",
    "description": "상태 확인 중...",
    "components":  [],
    "incidents":   [],
    "last_update": None,
    "error":       None,
}
_last_notified_indicator = None   # 알림 중복 방지


# ── 아이콘 생성 ───────────────────────────────────────────────────────────────
def make_icon(color_hex: str) -> Image.Image:
    """원형 트레이 아이콘 생성"""
    img  = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad  = 4
    draw.ellipse(
        [pad, pad, ICON_SIZE - pad, ICON_SIZE - pad],
        fill=color_hex,
    )
    # 'C' 텍스트 중앙에
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    except Exception:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        except Exception:
            font = ImageFont.load_default()

    text = "C"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (ICON_SIZE - tw) // 2 - bbox[0]
    y = (ICON_SIZE - th) // 2 - bbox[1]
    draw.text((x, y), text, fill="white", font=font)
    return img


# ── 시스템 알림 ───────────────────────────────────────────────────────────────
def send_notification(title: str, message: str):
    """플랫폼별 시스템 알림 발송"""
    try:
        from plyer import notification
        notification.notify(
            title=title,
            message=message,
            app_name="Claude Status",
            timeout=8,
        )
    except Exception:
        # fallback: macOS
        if sys.platform == "darwin":
            import subprocess
            safe_title   = title.replace('"', '\\"')
            safe_message = message.replace('"', '\\"')
            subprocess.Popen([
                "osascript", "-e",
                f'display notification "{safe_message}" with title "{safe_title}"'
            ])


# ── API 폴링 ─────────────────────────────────────────────────────────────────
def fetch_status() -> dict:
    resp = requests.get(API_URL, timeout=10)
    resp.raise_for_status()
    return resp.json()


def poll_loop(tray_icon):
    global _last_notified_indicator

    while True:
        try:
            data = fetch_status()

            indicator   = data["status"]["indicator"]
            description = data["status"]["description"]
            components  = [
                {
                    "name":   c["name"],
                    "status": c["status"],
                    "status_ko": COMP_STATUS_KO.get(c["status"], c["status"]),
                }
                for c in data.get("components", [])
                if c.get("group") is False or not c.get("group")
            ]
            incidents = data.get("incidents", [])

            state.update({
                "indicator":   indicator,
                "description": description,
                "components":  components,
                "incidents":   incidents,
                "last_update": datetime.now().strftime("%H:%M:%S"),
                "error":       None,
            })

            # 아이콘 갱신
            color = STATUS_MAP.get(indicator, STATUS_MAP["unknown"])[0]
            tray_icon.icon = make_icon(color)

            # 상태가 나빠졌을 때만 알림
            if indicator != "none" and indicator != _last_notified_indicator:
                _, ko_desc = STATUS_MAP.get(indicator, STATUS_MAP["unknown"])
                send_notification("⚠️ Claude 서비스 이상 감지", ko_desc)
            # 복구됐을 때도 알림
            elif indicator == "none" and _last_notified_indicator not in (None, "none", "unknown"):
                send_notification("✅ Claude 서비스 복구", "모든 시스템이 정상으로 돌아왔습니다.")

            _last_notified_indicator = indicator

        except Exception as exc:
            state.update({
                "indicator": "unknown",
                "error":     str(exc),
                "last_update": datetime.now().strftime("%H:%M:%S"),
            })
            tray_icon.icon = make_icon(STATUS_MAP["unknown"][0])

        # 메뉴 갱신
        tray_icon.menu = build_menu()
        time.sleep(POLL_SEC)


# ── 메뉴 빌드 ─────────────────────────────────────────────────────────────────
def build_menu():
    indicator   = state["indicator"]
    description = state["description"]
    last_update = state["last_update"] or "-"
    error       = state["error"]
    components  = state["components"]
    incidents   = state["incidents"]

    _, status_ko = STATUS_MAP.get(indicator, STATUS_MAP["unknown"])

    menu_items = []

    # 헤더: 전체 상태
    menu_items.append(item(f"Claude 서비스 상태", lambda: None, enabled=False))
    menu_items.append(item(f"{status_ko}", lambda: None, enabled=False))
    if error:
        menu_items.append(item(f"오류: {error[:60]}", lambda: None, enabled=False))
    menu_items.append(item(f"마지막 확인: {last_update}", lambda: None, enabled=False))
    menu_items.append(pystray.Menu.SEPARATOR)

    # 컴포넌트 목록 (이상 있는 것 먼저)
    if components:
        menu_items.append(item("── 컴포넌트 ──", lambda: None, enabled=False))
        abnormal = [c for c in components if c["status"] != "operational"]
        normal   = [c for c in components if c["status"] == "operational"]
        for c in abnormal + normal[:5]:   # 이상 전부 + 정상 최대 5개
            label = f"  {c['name']} : {c['status_ko']}"
            menu_items.append(item(label, lambda: None, enabled=False))
        menu_items.append(pystray.Menu.SEPARATOR)

    # 진행 중인 장애
    if incidents:
        menu_items.append(item(f"── 진행 중 장애 ({len(incidents)}건) ──", lambda: None, enabled=False))
        for inc in incidents[:3]:
            name = inc.get("name", "알 수 없음")[:50]
            menu_items.append(item(f"  • {name}", lambda: None, enabled=False))
        menu_items.append(pystray.Menu.SEPARATOR)

    # 액션 버튼
    menu_items.append(item("🌐 Status 페이지 열기", lambda icon, _: webbrowser.open(STATUS_URL)))
    menu_items.append(item("🔄 지금 새로고침", lambda icon, _: threading.Thread(
        target=lambda: force_refresh(icon), daemon=True
    ).start()))
    menu_items.append(pystray.Menu.SEPARATOR)
    menu_items.append(item("종료", quit_app))

    return pystray.Menu(*menu_items)


def force_refresh(tray_icon):
    """메뉴에서 수동 새로고침"""
    try:
        data = fetch_status()
        indicator   = data["status"]["indicator"]
        description = data["status"]["description"]
        components  = [
            {
                "name":      c["name"],
                "status":    c["status"],
                "status_ko": COMP_STATUS_KO.get(c["status"], c["status"]),
            }
            for c in data.get("components", [])
            if c.get("group") is False or not c.get("group")
        ]
        state.update({
            "indicator":   indicator,
            "description": description,
            "components":  components,
            "incidents":   data.get("incidents", []),
            "last_update": datetime.now().strftime("%H:%M:%S"),
            "error":       None,
        })
        color = STATUS_MAP.get(indicator, STATUS_MAP["unknown"])[0]
        tray_icon.icon = make_icon(color)
    except Exception as exc:
        state["error"] = str(exc)
    tray_icon.menu = build_menu()


def quit_app(icon, _):
    icon.stop()
    sys.exit(0)


# ── 진입점 ────────────────────────────────────────────────────────────────────
def main():
    print("Claude Status Tray 시작 중...")

    init_color = STATUS_MAP["unknown"][0]
    init_icon  = make_icon(init_color)

    tray = pystray.Icon(
        name="claude_status",
        icon=init_icon,
        title="Claude Status",
        menu=build_menu(),
    )

    # 폴링 스레드 시작
    poll_thread = threading.Thread(target=poll_loop, args=(tray,), daemon=True)
    poll_thread.start()

    print("트레이 아이콘 실행 중. 종료하려면 트레이 메뉴에서 '종료'를 선택하세요.")
    tray.run()


if __name__ == "__main__":
    main()
