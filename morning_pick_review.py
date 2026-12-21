import os
import json
import datetime
import requests
import yfinance as yf

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")

KR_TICKER_MAP = {
    "SK하이닉스": "000660.KS",
    "삼성전자": "005930.KS",
    "한미반도체": "042700.KS",
    "리노공업": "058470.KQ",
    "이수페타시스": "007660.KS",
    "HD현대일렉트릭": "267260.KS",
    "효성중공업": "298040.KS",
    "LS ELECTRIC": "010120.KS",
    "산일전기": "062040.KS",
    "제룡전기": "033100.KQ",
    "삼성바이오로직스": "207940.KS",
    "셀트리온": "068270.KS",
    "알테오젠": "196170.KQ",
    "유한양행": "000100.KS",
    "리가켐바이오": "141080.KQ",
    "코스맥스": "192820.KS",
    "아모레퍼시픽": "090430.KS",
    "한국콜마": "161890.KS",
    "실리콘투": "257720.KQ",
    "에이피알": "278470.KS",
    "LG에너지솔루션": "373220.KS",
    "에코프로비엠": "247540.KQ",
    "포스코퓨처엠": "003670.KS",
    "엘앤에프": "066970.KS",
    "삼성SDI": "006400.KS",
}

def main():
    kst = datetime.timezone(datetime.timedelta(hours=9))
    today_str = datetime.datetime.now(kst).strftime("%Y-%m-%d %H:%M")

    # 아침에 저장된 브리핑 JSON 읽기
    if not os.path.exists("latest_briefing.json"):
        print("latest_briefing.json 파일이 없습니다.")
        return

    with open("latest_briefing.json", "r", encoding="utf-8") as f:
        briefing = json.load(f)

    top_sectors = briefing.get("top_sectors", [])
    if not top_sectors:
        print("top_sectors 데이터가 없습니다.")
        return

    lines = [
        f"📊 [모닝픽 장마감 결산] 당일 수익률 리포트",
        f"📅 {today_str} KST 기준",
        f"🌅 아침 픽 기준: {briefing.get('updated_at', '')}",
        ""
    ]

    all_close_rets = []
    all_high_rets = []
    win_count = 0
    total_count = 0

    for rank, s in enumerate(top_sectors, 1):
        sector_name = s.get("sector", "")
        lines.append(f"⭐ [{rank}위] {sector_name} ({s.get('us_ticker', '')} {s.get('change_pct', 0):+.2f}%)")

        # 2단계 JSON(stock_details) 또는 기존 JSON(kr_stocks) 호환
        stock_names = []
        if "stock_details" in s:
            stock_names = [d["name"] for d in s["stock_details"]]
        else:
            stock_names = s.get("kr_stocks", [])[:5]

        sector_rets = []
        for idx, name in enumerate(stock_names, 1):
            ticker = KR_TICKER_MAP.get(name)
            if not ticker:
                lines.append(f"  {idx}. {name}: 티커 없음")
                continue

            try:
                hist = yf.Ticker(ticker).history(period="5d")
                if len(hist) >= 1:
                    today_open = float(hist["Open"].iloc[-1])
                    today_high = float(hist["High"].iloc[-1])
                    today_close = float(hist["Close"].iloc[-1])

                    if today_open > 0:
                        close_ret = ((today_close - today_open) / today_open) * 100
                        high_ret = ((today_high - today_open) / today_open) * 100

                        all_close_rets.append(close_ret)
                        all_high_rets.append(high_ret)
                        sector_rets.append(close_ret)
                        total_count += 1
                        if close_ret > 0:
                            win_count += 1

                        emoji = "🔴" if close_ret > 0 else ("🔵" if close_ret < 0 else "⚪")
                        lines.append(
                            f"  {idx}. {emoji} {name}: 시가대비 {close_ret:+.2f}% (장중최고 {high_ret:+.2f}%)"
                        )
                    else:
                        lines.append(f"  {idx}. {name}: 시가 데이터 없음")
            except Exception:
                lines.append(f"  {idx}. {name}: 조회 실패")

        if sector_rets:
            avg_s = sum(sector_rets) / len(sector_rets)
            lines.append(f"  └ 섹터 평균(종가): {avg_s:+.2f}%")
        lines.append("")

    if total_count > 0:
        avg_close = sum(all_close_rets) / total_count
        avg_high = sum(all_high_rets) / total_count
        win_rate = (win_count / total_count) * 100
        lines.append("📈 오늘의 종합 성적:")
        lines.append(f"• 승률(양봉 마감): {win_count}/{total_count}종목 ({win_rate:.0f}%)")
        lines.append(f"• 평균 수익률(시가→종가): {avg_close:+.2f}%")
        lines.append(f"• 평균 최고점(시가→고가): {avg_high:+.2f}%")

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
