import os
import json
import datetime
import requests
import yfinance as yf

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")

SECTOR_MAP = {
    "반도체": {
        "us_ticker": "SOXX",
        "kr_stocks": ["SK하이닉스", "삼성전자", "한미반도체", "리노공업", "이수페타시스"]
    },
    "전력기기/인프라": {
        "us_ticker": "XLI",
        "kr_stocks": ["HD현대일렉트릭", "효성중공업", "LS ELECTRIC", "산일전기", "제룡전기"]
    },
    "제약/바이오": {
        "us_ticker": "XLV",
        "kr_stocks": ["삼성바이오로직스", "셀트리온", "알테오젠", "유한양행", "리가켐바이오"]
    },
    "화장품/소비재": {
        "us_ticker": "XLY",
        "kr_stocks": ["코스맥스", "아모레퍼시픽", "한국콜마", "실리콘투", "에이피알"]
    },
    "2차전지/전기차": {
        "us_ticker": "LIT",
        "kr_stocks": ["LG에너지솔루션", "에코프로비엠", "포스코퓨처엠", "엘앤에프", "삼성SDI"]
    }
}

def main():
    results = []
    for sector_name, info in SECTOR_MAP.items():
        data = yf.Ticker(info["us_ticker"]).history(period="5d")
        if len(data) >= 2:
            prev_c = float(data["Close"].iloc[-2])
            last_c = float(data["Close"].iloc[-1])
            pct = ((last_c - prev_c) / prev_c) * 100
            results.append({
                "sector": sector_name,
                "us_ticker": info["us_ticker"],
                "change_pct": round(pct, 2),
                "kr_stocks": info["kr_stocks"]
            })

    results.sort(key=lambda x: x["change_pct"], reverse=True)
    top2 = results[:2]
    today_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    # JSON 저장 (웹앱 연동용: 기존 호환성을 위해 top_sector는 유지하고 top_sectors 추가)
    with open("latest_briefing.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": today_str,
                "sectors": results,
                "top_sector": top2[0],
                "top_sectors": top2
            },
            f,
            ensure_ascii=False,
            indent=2
        )

    # 텔레그램 메시지 생성 및 발송
    lines = [
        f"🌅 [모닝픽 7:30] 국내 증시 브리핑",
        f"📅 {today_str} 기준",
        "",
        "🔥 전일 미국 최강 섹터 TOP 2:"
    ]
    for rank, s in enumerate(top2, 1):
        lines.append(f"  {rank}위. {s['sector']} ({s['us_ticker']} {s['change_pct']:+.2f}%)")

    lines.append("")
    lines.append("📊 미국 섹터별 등락률 순위:")
    for r in results:
        lines.append(f"• {r['sector']} ({r['us_ticker']}): {r['change_pct']:+.2f}%")

    for rank, s in enumerate(top2, 1):
        lines.append("")
        lines.append(f"⭐ [{rank}위] {s['sector']} 추천 종목 TOP 5:")
        for idx, stock in enumerate(s["kr_stocks"][:5], 1):
            lines.append(f"  {idx}. {stock}")

    msg = "\n".join(lines)
    print(msg)

    if TG_TOKEN and TG_CHAT_ID:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        resp = requests.post(url, json={"chat_id": TG_CHAT_ID, "text": msg}, timeout=15)
        print("Telegram status:", resp.status_code, resp.text)
    else:
        print("TG_TOKEN or TG_CHAT_ID not set.")

if __name__ == "__main__":
    main()
