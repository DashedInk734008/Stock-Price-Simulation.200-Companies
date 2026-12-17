from datetime import datetime
import os
import smtplib
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from zoneinfo import ZoneInfo
import yfinance as yf

JST = ZoneInfo("Asia/Tokyo")
CSV_PATH = "prices.csv"

TICKERS_200 = [
    "7974.T", "6758.T", "7832.T", "9684.T", "9766.T", "9697.T", "6460.T", "3659.T", "4661.T", "4324.T",
    "4751.T", "4816.T", "9468.T", "9602.T", "8136.T", "9432.T", "9433.T", "9434.T", "9984.T", "6098.T",
    "4755.T", "4689.T", "6702.T", "6701.T", "4307.T", "9613.T", "2413.T", "3626.T", "2327.T", "3092.T",
    "4684.T", "9735.T", "4768.T", "3697.T", "4385.T", "9983.T", "3382.T", "8267.T", "9843.T", "7453.T",
    "7532.T", "8233.T", "3099.T", "3086.T", "8252.T", "8113.T", "4911.T", "4452.T", "3349.T", "3141.T",
    "7649.T", "8114.T", "8016.T", "8227.T", "9831.T", "8282.T", "8028.T", "8219.T", "9989.T", "9997.T",
    "2702.T", "9861.T", "7550.T", "3397.T", "3097.T", "3197.T", "8179.T", "7412.T", "9936.T", "7611.T",
    "3563.T", "7421.T", "8279.T", "3048.T", "3003.T", "2802.T", "2502.T", "2503.T", "2914.T", "2269.T",
    "2282.T", "2871.T", "2801.T", "2002.T", "2897.T", "2206.T", "2229.T", "2267.T", "2587.T", "2121.T",
    "2607.T", "2264.T", "2201.T", "2212.T", "2593.T", "7203.T", "7267.T", "7201.T", "6902.T", "7269.T",
    "7270.T", "7261.T", "5108.T", "9020.T", "9022.T", "9021.T", "9202.T", "9201.T", "9101.T", "9104.T",
    "9107.T", "9603.T", "7013.T", "9001.T", "9005.T", "9007.T", "9008.T", "9009.T", "9041.T", "9042.T",
    "9062.T", "9064.T", "5101.T", "6674.T", "7259.T", "6501.T", "6503.T", "6752.T", "6861.T", "8035.T",
    "6857.T", "6981.T", "7741.T", "6367.T", "7751.T", "4901.T", "7936.T", "7911.T", "7912.T", "6301.T",
    "7011.T", "6762.T", "6954.T", "6326.T", "6146.T", "6273.T", "6920.T", "6971.T", "6723.T", "6869.T",
    "7733.T", "7309.T", "7951.T", "7952.T", "7988.T", "5332.T", "5938.T", "6506.T", "6645.T", "7731.T",
    "8306.T", "8316.T", "8411.T", "8766.T", "8630.T", "8725.T", "8591.T", "8604.T", "8058.T", "8001.T",
    "8031.T", "8053.T", "8002.T", "8801.T", "8802.T", "1925.T", "1928.T", "9502.T", "9503.T", "5401.T",
    "4502.T", "4568.T", "4503.T", "4519.T", "4063.T", "5020.T", "1605.T", "7182.T", "6178.T", "1801.T",
    "1802.T", "1803.T", "1812.T", "8308.T", "8309.T", "8697.T", "8750.T", "5803.T", "5802.T", "3407.T",
]


def fetch_latest_price(ticker: str):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="5d")
        if hist is not None and not hist.empty:
            closes = [float(v) for v in hist["Close"].dropna().tolist()]
            if closes:
                return round(closes[-1], 2)
        info = getattr(stock, "fast_info", None)
        if info:
            val = info.get("lastPrice") if hasattr(info, "get") else getattr(info, "lastPrice", None)
            if val is not None and float(val) > 0:
                return round(float(val), 2)
    except Exception:
        pass
    return None


def build_csv(path: str) -> int:
    lines = ["code,price"]
    count = 0
    for ticker in TICKERS_200:
        code = ticker.replace(".T", "")
        price = fetch_latest_price(ticker)
        if price is not None and price > 0:
            price_out = int(price) if float(price).is_integer() else price
            lines.append(f"{code},{price_out}")
            count += 1
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return count


def send_email_with_csv(csv_path: str, fetched_count: int):
    smtp_host = os.environ["SMTP_HOST"]
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ["SMTP_USER"]
    smtp_pass = os.environ["SMTP_PASS"]
    mail_to = os.environ["MAIL_TO"]

    now_jst = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S JST")

    msg = MIMEMultipart()
    msg["From"] = smtp_user
    msg["To"] = mail_to
    msg["Subject"] = f"日本株CSV（{fetched_count}/{len(TICKERS_200)}社） - {now_jst}"

    body = (
        f"取得日時: {now_jst}\n"
        f"取得できた銘柄数: {fetched_count} / {len(TICKERS_200)} 社\n\n"
        "添付の prices.csv をHTMLシミュレーターの「CSVファイル読み込む」から読み込んでください。"
    )
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with open(csv_path, "rb") as f:
        part = MIMEBase("text", "csv", charset="utf-8")
        part.set_payload(f.read())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(csv_path)}"')
    msg.attach(part)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)


def main():
    fetched_count = build_csv(CSV_PATH)
    send_email_with_csv(CSV_PATH, fetched_count)
    print(f"Sent {CSV_PATH} with {fetched_count} stocks.")


if __name__ == "__main__":
    main()