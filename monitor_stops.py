import datetime
import json
import os
import requests
import yfinance as yf

TG_TOKEN = os.environ.get("TG_TOKEN", "")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "")
ALERT_LOG_FILE = "alert_log.json"


def send_telegram(msg):
  if TG_TOKEN and TG_CHAT_ID:
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    requests.post(
        url, json={"chat_id": TG_CHAT_ID, "text": msg}, timeout=15
    )


def load_alert_log(today_key):
  if os.path.exists(ALERT_LOG_FILE):
    try:
      with open(ALERT_LOG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if data.get("date") == today_key:
          return data
    except Exception:
      pass
  return {"date": today_key, "sent": []}


def save_alert_log(data):
  with open(ALERT_LOG_FILE, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)


def main():
  kst = datetime.timezone(datetime.timedelta(hours=9))
  now = datetime.datetime.now(kst)
  today_key = now.strftime("%Y-%m-%d")
  time_str = now.strftime("%H:%M")

  if not os.path.exists("latest_briefing.json"):
    print("latest_briefing.json 파일이 없습니다.")
    return

  with open("latest_briefing.json", "r", encoding="utf-8") as f:
    briefing = json.load(f)

  picks = briefing.get("daytrade_picks", [])
  if not picks:
    print("감시할 daytrade_picks 종목이 없습니다.")
    return

  alert_log = load_alert_log(today_key)
  sent_keys = set(alert_log.get("sent", []))
  newly_sent = []

  for p in picks:
    name = p.get("name", "")
    ticker = p.get("ticker", "")
    stop_price = p.get("stop_price")
    target_price = p.get("target_price")

    if not ticker or not stop_price:
      continue

    try:
      # 당일 5분봉으로 최신 가격 조회
      hist = yf.Ticker(ticker).history(period="1d", interval="5m")
      if hist.empty:
        hist = yf.Ticker(ticker).history(period="1d")
      if hist.empty:
        continue

      curr_price = float(hist["Close"].iloc[-1])

      # 1) 손절가 이탈 알림 (중복 발송 방지)
      stop_key = f"{name}_STOP"
      if curr_price <= stop_price and stop_key not in sent_keys:
        msg = (
            f"🚨 [손절가 이탈 경고] {time_str} KST\n"
            f"• 종목: {name}\n"
            f"• 현재가: {int(curr_price):,}원\n"
            f"• 손절가: {int(stop_price):,}원\n"
            f"→ 리스크 관리 기준에 도달했습니다. 대응을 확인하세요."
        )
        print(msg)
        send_telegram(msg)
        sent_keys.add(stop_key)
        newly_sent.append(stop_key)

      # 2) 목표가 도달 알림 (중복 발송 방지)
      target_key = f"{name}_TARGET"
      if (
          target_price
          and curr_price >= target_price
          and target_key not in sent_keys
      ):
        msg = (
            f"🎯 [목표가 도달 알림] {time_str} KST\n"
            f"• 종목: {name}\n"
            f"• 현재가: {int(curr_price):,}원\n"
            f"• 목표가: {int(target_price):,}원\n"
            f"→ 1차 목표가(+3%)에 도달했습니다. 분할 익절을 검토하세요."
        )
        print(msg)
        send_telegram(msg)
        sent_keys.add(target_key)
        newly_sent.append(target_key)

    except Exception as e:
      print(f"{name} 조회 오류: {e}")

  if newly_sent:
    alert_log["sent"] = sorted(list(sent_keys))
    save_alert_log(alert_log)
    print("신규 알림 발송 완료:", newly_sent)
  else:
    print("도달한 손절가/목표가 없음.")


if __name__ == "__main__":
  main()
