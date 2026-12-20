name: MorningPick 07:30 Briefing

on:
  schedule:
    # 평일 한국시간 오전 7시 30분 (UTC 22:30)
    - cron: '30 22 * * 0-4'
  workflow_dispatch:

permissions:
  contents: write

jobs:
  run-briefing:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install yfinance requests

      - name: Run MorningPick analysis & send Telegram
        env:
          TG_TOKEN: ${{ secrets.TG_TOKEN }}
          TG_CHAT_ID: ${{ secrets.TG_CHAT_ID }}
        run: python morning_pick.py

      - name: Commit latest briefing JSON
        run: |
          git config --local user.email "github-actions[bot]@users.noreply.github.com"
          git config --local user.name "github-actions[bot]"
          git add latest_briefing.json
          git diff --staged --quiet || git commit -m "chore: update latest_briefing.json"
          git push
