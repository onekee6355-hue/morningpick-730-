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

def round_kr_tick(price):
    """한국 주식 시장 호가 단위에 맞춰 반올림"""
    price = float(price)
    if price < 2000:
        tick = 1
    elif price < 5000:
        tick = 5
    elif price < 20000:
        tick = 10
    elif price < 50000:
        tick = 50
    elif price < 200000:
        tick = 100
    elif price < 500000:
        tick = 500
    else:
        tick = 1000
    return int(round(price / tick) * tick)

def get_macro_summary():
    """나스닥 선물, 원/달러 환율, VIX(공포지수) 조회"""
    macro_tickers = {
        "나스닥 선물": "NQ=F",
        "원/달러 환율": "KRW=X",
        "VIX(공포지수)": "^VIX",
    }
    macro_data = []
    macro_lines = []

    for name, ticker in macro_tickers.items():
        try:
            hist = yf.Ticker(ticker).history(period="5d")
            if len(hist) >= 2:
                prev_c = float(hist["Close"].iloc[-2])
                last_c = float(hist["Close"].iloc[-1])
                pct = ((last_c - prev_c) / prev_c) * 100

                if name == "원/달러 환율":
                    val_str = f"{last_c:,.1f}원"
                elif name == "VIX(공포지수)":
                    val_str = f"{last_c:.2f}"
                else:
                    val_str = f"{last_c:,.1f}"

                macro_data.append({
                    "name": name,
                    "ticker": ticker,
                    "value": round(last_c, 2),
                    "change_pct": round(pct, 2)
                })
                macro_lines.append(f"• {name}: {val_str} ({pct:+.2f}%)")
        except Exception:
            macro_lines.append(f"• {name}: 조회 실패")

    return macro_data, macro_lines

def get_kr_stock_info(stock_name, sector_name="", is_top2_sector=False):
    """국내 종목 분석 + 당일매매 매수가·목표가·손절가 산출"""
    ticker = KR_TICKER_MAP.get(stock_name)
    if not ticker:
        return None
    try:
        hist = yf.Ticker(ticker).history(period="1mo")
        if len(hist) >= 5:
            prev_c = float(hist["Close"].iloc[-2])
            last_o = float(hist["Open"].iloc[-1])
            last_h = float(hist["High"].iloc[-1])
            last_l = float(hist["Low"].iloc[-1])
            last_c = float(hist["Close"].iloc[-1])
            pct = ((last_c - prev_c) / prev_c) * 100

            # 5일 이동평균선 계산
            ma5 = float(hist["Close"].iloc[-5:].mean())
            is_above_ma5 = last_c >= ma5
            ma5_tag = "5일선위✅" if is_above_ma5 else "5일선아래⚠️"

            last_vol = float(hist["Volume"].iloc[-1])
            avg_vol = float(hist["Volume"].iloc[:-1].mean())
            vol_ratio = (last_vol / avg_vol) if avg_vol > 0 else 0

            range_pct = ((last_h - last_l) / last_o * 100) if last_o > 0 else 0

            # --- 매수가 / 목표가 / 손절가 산출 ---
            # 눌림목 기준: 전일 종가의 -1.0%와 5일선 중 더 높은 값(단, 전일 종가 이하)을 기준 매수가로 설정
            pullback_price = last_c * 0.99
            if is_above_ma5:
                entry_low = round_kr_tick(min(pullback_price, max(ma5, last_c * 0.98)))
                entry_high = round_kr_tick(last_c)
            else:
                entry_low = round_kr_tick(last_c * 0.985)
                entry_high = round_kr_tick(last_c * 0.995)

            mid_entry = (entry_low + entry_high) / 2
            target_price = round_kr_tick(mid_entry * 1.03)   # +3.0% 1차 목표가
            stop_price = round_kr_tick(mid_entry * 0.975)    # -2.5% 손절가

            # --- 당일매매 적합도 스코어 계산 ---
            score = 0
            if is_above_ma5:
                score += 15
            else:
                score -= 25

            if vol_ratio >= 2.0:
                score += 50
            elif vol_ratio >= 1.5:
                score += 40
            elif vol_ratio >= 1.2:
                score += 30
            elif vol_ratio >= 0.9:
                score += 15

            if range_pct >= 4.0:
                score += 30
            elif range_pct >= 2.5:
                score += 20
            elif range_pct >= 1.5:
                score += 10

            if -1.0 <= pct <= 6.0:
                score += 20
            elif 6.0 < pct <= 12.0:
                score += 10
            elif pct > 12.0:
                score -= 10

            if is_top2_sector:
                score += 15

            vol_tag = f"거래 {vol_ratio:.1f}배"
            if vol_ratio >= 1.2:
                vol_tag += "🔥"

            if not is_above_ma5:
                tip = "하락추세·관망"
            elif pct >= 7.0:
                tip = "과열주의·눌림목"
            elif vol_ratio >= 1.5 and pct > 0:
                tip = "시초가돌파·수급강함"
            elif vol_ratio >= 1.2:
                tip = "거래량유입·관심"
            else:
                tip = "보수적·눌림대기"

            return {
                "name": stock_name,
                "sector": sector_name,
                "ticker": ticker,
                "close": round_kr_tick(last_c),
                "change_pct": round(pct, 2),
                "vol_ratio": round(vol_ratio, 2),
                "range_pct": round(range_pct, 2),
                "above_ma5": is_above_ma5,
                "entry_low": entry_low,
                "entry_high": entry_high,
                "target_price": target_price,
                "stop_price": stop_price,
                "score": score,
                "tip": tip,
                "text": f"{stock_name} (전일 {pct:+.2f}% | {vol_tag} | {ma5_tag})"
            }
    except Exception:
        pass
    return None

def main():
    kst = datetime.timezone(datetime.timedelta(hours=9))
    today_str = datetime.datetime.now(kst).strftime("%Y-%m-%d %H:%M")

    # 1. 장전 핵심 매크로 지표 조회
    macro_data, macro_lines = get_macro_summary()

    # 2. 미국 섹터별 등락률 조회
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
    top2_names = {s["sector"] for s in top2}

    # 3. 전체 25개 종목 스캔 및 당일매매 점수 계산
    all_stock_infos = []
    sector_stock_map = {}

    for sector_name, info in SECTOR_MAP.items():
        is_top2 = sector_name in top2_names
        stock_list = []
        for stock in info["kr_stocks"]:
            s_info = get_kr_stock_info(stock, sector_name, is_top2_sector=is_top2)
            if s_info:
                all_stock_infos.append(s_info)
                stock_list.append(s_info)
            else:
                stock_list.append({"name": stock, "text": stock})
        sector_stock_map[sector_name] = stock_list

    above_ma5_stocks = [s for s in all_stock_infos if s.get("above_ma5")]
    candidates = above_ma5_stocks if len(above_ma5_stocks) >= 5 else all_stock_infos

    daytrade_picks = sorted(
        candidates,
        key=lambda x: (x["score"], x["vol_ratio"]),
        reverse=True
    )[:5]

    top2_details = []
    for s in top2:
        top2_details.append({
            **s,
            "stock_details": sector_stock_map.get(s["sector"], [])[:5]
        })

    # 4. JSON 저장
    with open("latest_briefing.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": today_str,
                "macro": macro_data,
                "daytrade_picks": daytrade_picks,
                "sectors": results,
                "top_sector": top2[0],
                "top_sectors": top2_details
            },
            f,
            ensure_ascii=False,
            indent=2
        )

        # 5. 텔레그램 메시지 생성 및 발송 (깔끔한 카드형 레이아웃)
    macro_summary_parts = []
    for m in macro_data:
        short_name = m["name"].replace("나스닥 선물", "나스닥").replace("원/달러 환율", "환율").replace("VIX(공포지수)", "VIX")
        if "환율" in m["name"]:
            macro_summary_parts.append(f"{short_name} {m['value']:,.1f}원")
        elif "VIX" in m["name"]:
            macro_summary_parts.append(f"{short_name} {m['value']:.1f}")
        else:
            macro_summary_parts.append(f"{short_name} {m['change_pct']:+.2f}%")
    macro_one_line = " | ".join(macro_summary_parts) if macro_summary_parts else "조회 실패"

    lines = [
        f"🌅 <b>모닝픽 7:30</b>  |  {today_str} KST",
        "────────────────────",
        f"🌐 {macro_one_line}",
        "",
        "⚡ <b>오늘의 단타 TOP 5</b>",
        "────────────────────",
    ]

    for idx, p in enumerate(daytrade_picks, 1):
        ma_icon = "✅" if p.get("above_ma5") else "⚠️"
        lines.append(f"<b>{idx}. {p['name']}</b> ({p['sector']}) {ma_icon}")
        lines.append(f"• 매수  <b>{p['entry_low']:,} ~ {p['entry_high']:,}원</b>")
        lines.append(f"• 목표  {p['target_price']:,}원 (+3.0%)")
        lines.append(f"• 손절  {p['stop_price']:,}원 (-2.5%)")
        lines.append(f"• 전일 {p['change_pct']:+.2f}% | 거래 {p['vol_ratio']:.1f}배 | {p['tip']}")
        lines.append("")

    lines.append("────────────────────")
    lines.append("🔥 <b>미국 최강 섹터 TOP 2</b>")
    for rank, s in enumerate(top2_details, 1):
        lines.append(f"{rank}위 {s['sector']} ({s['us_ticker']} {s['change_pct']:+.2f}%)")

    msg = "\n".join(lines)
    print(msg)

    if TG_TOKEN and TG_CHAT_ID:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        resp = requests.post(
            url,
            json={"chat_id": TG_CHAT_ID, "text": msg, "parse_mode": "HTML"},
            timeout=15
        )
        print("Telegram status:", resp.status_code, resp.text)
    else:
        print("TG_TOKEN or TG_CHAT_ID not set.")

