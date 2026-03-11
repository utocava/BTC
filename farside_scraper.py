import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from datetime import datetime

GMAIL_USER = os.environ["GMAIL_USER"]
GMAIL_PASSWORD = os.environ["GMAIL_APP_PASSWORD"]
EMAIL_TO = os.environ["EMAIL_TO"]

URL = "https://farside.co.uk/btc/"

def scrape_farside():
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(URL, headers=headers, timeout=15)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    tables = soup.find_all("table")
    if not tables:
        return None, "Nessuna tabella trovata nella pagina."

    # Prendi la tabella principale (prima grande)
    table = tables[0]
    rows = table.find_all("tr")

    headers_row = [th.get_text(strip=True) for th in rows[0].find_all(["th", "td"])]

    data_rows = []
    for row in rows[1:]:
        cols = [td.get_text(strip=True) for td in row.find_all(["td", "th"])]
        if cols:
            data_rows.append(cols)

    # Ultima riga con dati = giorno più recente
    last_row = None
    for row in reversed(data_rows):
        if any(c.strip() not in ("", "-") for c in row[1:]):
            last_row = row
            break

    return headers_row, data_rows, last_row


def build_html(headers_row, data_rows, last_row):
    today = datetime.now().strftime("%d %B %Y")

    # Tabella completa (ultime 30 righe)
    recent_rows = [r for r in data_rows if any(c.strip() not in ("", "-") for c in r[1:])][-30:]

    def cell_color(value):
        try:
            v = float(value.replace(",", "").replace("−", "-").replace("–", "-"))
            if v > 0:
                return "#d4edda"  # verde
            elif v < 0:
                return "#f8d7da"  # rosso
        except:
            pass
        return "#ffffff"

    rows_html = ""
    for row in recent_rows:
        cells = ""
        for i, c in enumerate(row):
            bg = cell_color(c) if i > 0 else "#f8f9fa"
            cells += f'<td style="padding:6px 10px; border:1px solid #dee2e6; background:{bg}; font-size:13px;">{c}</td>'
        rows_html += f"<tr>{cells}</tr>"

    headers_html = "".join(
        f'<th style="padding:8px 10px; background:#1a1a2e; color:white; border:1px solid #dee2e6; font-size:13px;">{h}</th>'
        for h in headers_row
    )

    # Ultimo giorno highlight
    last_day_html = ""
    if last_row:
        items = ""
        for h, v in zip(headers_row[1:], last_row[1:]):
            if v.strip() in ("", "-"):
                continue
            try:
                val = float(v.replace(",", "").replace("−", "-").replace("–", "-"))
                color = "#28a745" if val > 0 else "#dc3545"
                sign = "▲" if val > 0 else "▼"
            except:
                color = "#6c757d"
                sign = ""
            items += f"""
            <div style="display:inline-block; margin:6px; padding:10px 16px; background:#f8f9fa;
                        border-left:4px solid {color}; border-radius:4px; min-width:120px;">
                <div style="font-size:11px; color:#6c757d; margin-bottom:4px;">{h}</div>
                <div style="font-size:16px; font-weight:bold; color:{color};">{sign} {v}</div>
            </div>"""
        last_day_html = f"""
        <div style="margin-bottom:30px;">
            <h2 style="color:#1a1a2e; border-bottom:2px solid #f0a500; padding-bottom:8px;">
                📅 Ultimo giorno disponibile: {last_row[0]}
            </h2>
            <div>{items}</div>
        </div>"""

    html = f"""
    <html><body style="font-family: Arial, sans-serif; max-width:900px; margin:auto; padding:20px; color:#333;">
        <div style="background:#1a1a2e; color:white; padding:20px 30px; border-radius:8px; margin-bottom:25px;">
            <h1 style="margin:0; font-size:22px;">₿ Farside BTC ETF Inflows</h1>
            <p style="margin:5px 0 0; color:#aaa; font-size:14px;">Aggiornamento del {today}</p>
        </div>

        {last_day_html}

        <h2 style="color:#1a1a2e; border-bottom:2px solid #f0a500; padding-bottom:8px;">
            📊 Storico ultimi 30 giorni
        </h2>
        <div style="overflow-x:auto;">
            <table style="border-collapse:collapse; width:100%; font-family:Arial,sans-serif;">
                <thead><tr>{headers_html}</tr></thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>

        <p style="margin-top:20px; font-size:12px; color:#aaa;">
            Fonte: <a href="{URL}">{URL}</a> — Script automatico via GitHub Actions
        </p>
    </body></html>
    """
    return html


def send_email(subject, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = EMAIL_TO
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_PASSWORD)
        server.sendmail(GMAIL_USER, EMAIL_TO, msg.as_string())
    print(f"✅ Email inviata a {EMAIL_TO}")


def main():
    print("🔍 Scraping Farside BTC...")
    result = scrape_farside()

    if result[0] is None:
        print("❌ Errore:", result[1])
        return

    headers_row, data_rows, last_row = result
    print(f"✅ Dati trovati. Ultimo giorno: {last_row[0] if last_row else 'N/A'}")

    html = build_html(headers_row, data_rows, last_row)
    today_str = datetime.now().strftime("%d/%m/%Y")
    send_email(f"₿ Farside BTC ETF Inflows — {today_str}", html)


if __name__ == "__main__":
    main()
