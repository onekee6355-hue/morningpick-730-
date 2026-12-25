import datetime
import json
import os
import requests
import yfinance as yf

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")

KR_TICKER_MAP = {
    # 1. 반도체 (8)
    "SK하이닉스": "000660.KS",
    "삼성전자": "005930.KS",
    "한미반도체": "042700.KS",
    "리노공업": "058470.KQ",
    "이수페타시스": "007660.KS",
    "주성엔지니어링": "036930.KQ",
    "HPSP": "403870.KQ",
    "테크윙": "089030.KQ",
    # 2. 전력기기/인프라 (8)
    "HD현대일렉트릭": "267260.KS",
    "효성중공업": "298040.KS",
    "LS ELECTRIC": "010120.KS",
    "산일전기": "062040.KS",
    "제룡전기": "033100.KQ",
    "비에이치아이": "083650.KQ",
    "두산에너빌리티": "034020.KS",
    "일진전기": "103590.KS",
    # 3. 방산/우주항공 (5)
    "한화에어로스페이스": "012450.KS",
    "LIG넥스원": "079550.KS",
    "현대로템": "064350.KS",
    "한국항공우주": "047810.KS",
    "풍산": "103140.KS",
    # 4. 조선/해운 (5)
    "HD현대중공업": "329180.KS",
    "삼성중공업": "010140.KS",
    "한화오션": "042660.KS",
    "HMM": "011200.KS",
    "HD한국조선해양": "009540.KS",
    # 5. 제약/바이오 (7)
    "삼성바이오로직스": "207940.KS",
    "셀트리온": "068270.KS",
    "알테오젠": "196170.KQ",
    "유한양행": "000100.KS",
    "리가켐바이오": "141080.KQ",
    "한미약품": "128940.KS",
    "동구바이오제약": "006620.KQ",
    # 6. 화장품/소비재 (6)
    "코스맥스": "192820.KS",
    "아모레퍼시픽": "090430.KS",
    "한국콜마": "161890.KS",
    "실리콘투": "257720.KQ",
    "에이피알": "278470.KS",
    "브이티": "018290.KQ",
    # 7. 2차전지/소재 (6)
    "LG에너지솔루션": "373220.KS",
    "에코프로비엠": "247540.KQ",
    "포스코퓨처엠": "003670.KS",
    "엘앤에프": "066970.KS",
    "삼성SDI": "006400.KS",
    "POSCO홀딩스": "005490.KS",
    # 8. AI/SW·로봇 (5)
    "현대오토에버": "307950.KS",
    "HS효성첨단소재": "298050.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
    "레인보우로보틱스": "277810.KQ",
    # 9. 금융/밸류업 (5)
    "KB금융": "105560.KS",
    "신한지주": "055550.KS",
    "하나금융지주": "086790.KS",
    "메리츠금융지주": "138040.KS",
    "삼성화재": "000810.KS",
    # 10. 자동차/모빌리티 (5)
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "현대모비스": "012330.KS",
    "에스엘": "005850.KS",
    "화신": "010690.KS",
}

SECTOR_MAP = {
    "반도체": {
        "us_ticker": "SOXX",
        "kr_stocks": [
            "SK하이닉스",
            "삼성전자",
            "한미반도체",
            "리노공업",
            "이수페타시스",
            "주성엔지니어링",
            "HPSP",
            "테크윙",
        ],
    },
    "전력기기/인프라": {
        "us_ticker": "XLI",
        "kr_stocks": [
            "HD현대일렉트릭",
            "효성중공업",
            "LS ELECTRIC",
            "산일전기",
            "제룡전기",
            "비에이치아이",
            "두산에너빌리티",
            "일진전기",
        ],
    },
    "방산/우주항공": {
        "us_ticker": "ITA",
        "kr_stocks": [
            "한화에어로스페이스",
            "LIG넥스원",
            "현대로템",
            "한국항공우주",
            "풍산",
        ],
    },
    "조선/해운": {
        "us_ticker": "SEA",
        "kr_stocks": [
            "HD현대중공업",
            "삼성중공업",
            "한화오션",
            "HMM",
            "HD한국조선해양",
        ],
    },
    "제약/바이오": {
        "us_ticker": "XLV",
        "kr_stocks": [
            "삼성바이오로직스",
            "셀트리온",
            "알테오젠",
            "유한양행",
            "리가켐바이오",
            "한미약품",
            "동구바이오제약",
        ],
    },
    "화장품/소비재": {
        "us_ticker": "XLY",
        "kr_stocks": [
            "코스맥스",
            "아모레퍼시픽",
            "한국콜마",
            "실리콘투",
            "에이피알",
            "브이티",
        ],
    },
    "2차전지/소재": {
        "us_ticker": "LIT",
        "kr_stocks": [
            "LG에너지솔루션",
            "에코프로비엠",
            "포스코퓨처엠",
            "엘앤에프",
            "삼성SDI",
            "POSCO홀딩스",
        ],
    },
    "AI/SW·로봇": {
        "us_ticker": "QQQ",
        "kr_stocks": [
            "현대오토에버",
            "HS효성첨단소재",
            "NAVER",
            "카카오",
            "레인보우로보틱스",
        ],
    },
    "금융/밸류업": {
        "us_ticker": "XLF",
        "kr_stocks": [
            "KB금융",
            "신한지주",
            "하나금융지주",
            "메리츠금융지주",
            "삼성화재",
        ],
    },
    "자동차/모빌리티": {
        "us_ticker": "CARZ",
        "kr_stocks": ["현대차", "기아", "현대모비스", "에스엘", "화신"],
    },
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
  macro_tickers = {
      "나스닥 선물": "NQ=F",
      "원/달러 환율": "KRW=X",
      "VIX(공포지수)": "^VIX",
  }
  macro_data = []
  for name, ticker in macro_tickers.items():
    try:
      hist = yf.Ticker(ticker).history(period="5d")
      if len(hist) >= 2:
        prev_c = float(hist["Close"].iloc[-2])
        last_c = float(hist["Close"].iloc[-1])
        pct = ((last_c - prev_c) / prev_c) * 100
        macro_data.append({
            "name": name,
            "ticker": ticker,
            "value": round(last_c, 2),
            "change_pct": round(pct, 2),
        })
    except Exception:
      pass
  return macro_data


def get_kr_stock_info(stock_name, sector_name="", is_top2_sector=False):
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

      # 5일 이동평균선 추세 필터
      ma5 = float(hist["Close"].iloc[-5:].mean())
      is_above_ma5 = last_c >= ma5

      # 거래량 배수 & 변동폭
      last_vol = float(hist["Volume"].iloc[-1])
      avg_vol = float(hist["Volume"].iloc[:-1].mean())
      vol_ratio = (last_vol / avg_vol) if avg_vol > 0 else 0
      range_pct = ((last_h - last_l) / last_o * 100) if last_o > 0 else 0

      # 매수가 / 목표가 / 손절가 계산
      pullback_price = last_c * 0.99
      if is_above_ma5:
        entry_low = round_kr_tick(min(pullback_price, max(ma5, last_c * 0.98)))
        entry_high = round_kr_tick(last_c)
      else:
        entry_low = round_kr_tick(last_c * 0.985)
        entry_high = round_kr_tick(last_c * 0.995)

      mid_entry = (entry_low + entry_high) / 2
      target_price = round_kr_tick(mid_entry * 1.03)
      stop_price = round_kr_tick(mid_entry * 0.975)

      # 당일매매 점수 계산
      score = 0
      score += 15 if is_above_ma5 else -25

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
          "text": f"{stock_name} (전일 {pct:+.2f}% | 거래 {vol_ratio:.1f}배)",
      }
  except Exception:
    pass
  return None


def main():
  kst = datetime.timezone(datetime.timedelta(hours=9))
  today_str = datetime.datetime.now(kst).strftime("%Y-%m-%d %H:%M")

  # 1. 장전 매크로 지표
  macro_data = get_macro_summary()

  # 2. 미국 섹터 등락률
  results = []
  for sector_name, info in SECTOR_MAP.items():
    try:
      data = yf.Ticker(info["us_ticker"]).history(period="5d")
      if len(data) >= 2:
        prev_c = float(data["Close"].iloc[-2])
        last_c = float(data["Close"].iloc[-1])
        pct = ((last_c - prev_c) / prev_c) * 100
        results.append({
            "sector": sector_name,
            "us_ticker": info["us_ticker"],
            "change_pct": round(pct, 2),
            "kr_stocks": info["kr_stocks"],
        })
    except Exception:
      pass

  results.sort(key=lambda x: x["change_pct"], reverse=True)
  top2 = results[:2]
  top2_names = {s["sector"] for s in top2}

  # 3. 전체 60개 종목 분석 & TOP 5 선정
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
  candidates = (
      above_ma5_stocks if len(above_ma5_stocks) >= 5 else all_stock_infos
  )

  daytrade_picks = sorted(
      candidates, key=lambda x: (x["score"], x["vol_ratio"]), reverse=True
  )[:5]

  top2_details = [
      {**s, "stock_details": sector_stock_map.get(s["sector"], [])[:5]}
      for s in top2
  ]

  # 4. JSON 저장 (웹앱 연동용)
  with open("latest_briefing.json", "w", encoding="utf-8") as f:
    json.dump(
        {
            "updated_at": today_str,
            "macro": macro_data,
            "daytrade_picks": daytrade_picks,
            "sectors": results,
            "top_sector": top2[0] if top2 else {},
            "top_sectors": top2_details,
        },
        f,
        ensure_ascii=False,
        indent=2,
    )

  # 5. 텔레그램 메시지 발송
  macro_summary_parts = []
  for m in macro_data:
    short_name = (
        m["name"]
        .replace("나스닥 선물", "나스닥")
        .replace("원/달러 환율", "환율")
        .replace("VIX(공포지수)", "VIX")
    )
    if "환율" in m["name"]:
      macro_summary_parts.append(f"{short_name} {m['value']:,.1f}원")
    elif "VIX" in m["name"]:
      macro_summary_parts.append(f"{short_name} {m['value']:.1f}")
    else:
      macro_summary_parts.append(f"{short_name} {m['change_pct']:+.2f}%")
  macro_one_line = (
      " | ".join(macro_summary_parts) if macro_summary_parts else "조회 실패"
  )

  lines = [
      f"🌅 모닝픽 7:30  |  {today_str} KST",
      "────────────────────",
      f"🌐 {macro_one_line}",
      "",
      "⚡ 오늘의 단타 TOP 5 (60종목 스캔)",
      "────────────────────",
  ]

  for idx, p in enumerate(daytrade_picks, 1):
    ma_icon = "✅" if p.get("above_ma5") else "⚠️"
    lines.append(f"{idx}. {p['name']} ({p['sector']}) {ma_icon}")
    lines.append(f"• 매수  {p['entry_low']:,} ~ {p['entry_high']:,}원")
    lines.append(f"• 목표  {p['target_price']:,}원 (+3.0%)")
    lines.append(f"• 손절  {p['stop_price']:,}원 (-2.5%)")
    lines.append(
        f"• 전일 {p['change_pct']:+.2f}% | 거래 {p['vol_ratio']:.1f}배 |"
        f" {p['tip']}"
    )
    lines.append("")

  lines.append("────────────────────")
  lines.append("🔥 미국 최강 섹터 TOP 2")
  for rank, s in enumerate(top2_details, 1):
    lines.append(
        f"{rank}위 {s['sector']} ({s['us_ticker']} {s['change_pct']:+.2f}%)"
    )

  msg = "\n".join(lines)
  print(msg)

  if TG_TOKEN and TG_CHAT_ID:
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    resp = requests.post(
        url, json={"chat_id": TG_CHAT_ID, "text": msg}, timeout=15
    )
    print("Telegram status:", resp.status_code, resp.text)
  else:
    print("TG_TOKEN or TG_CHAT_ID not set.")


if __name__ == "__main__":
  main()
