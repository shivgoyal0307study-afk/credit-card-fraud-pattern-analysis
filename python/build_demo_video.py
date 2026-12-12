"""
Automated Demo Video Generator for Credit Card Transaction & Fraud Pattern Analysis
===================================================================================
Captures live interactive screenshots of `dashboard_preview/index.html` using
headless Microsoft Edge (Selenium), renders presentation slides incorporating the
Star Schema diagram, analytics charts, Python/Oracle SQL snippets, synthesizes
scene narration using Windows System.Speech TTS, and muxes a 1600x900 MP4 video
into `demo/credit_card_fraud_demo.mp4` via ffmpeg.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import time
import wave
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import Select

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo"
OUTPUT_MP4 = DEMO_DIR / "credit_card_fraud_demo.mp4"
WIDTH, HEIGHT = 1600, 900
FPS = 24


def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    """Load a clean Windows system font with graceful fallback."""
    candidates = []
    win_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    if mono:
        candidates = ["consolab.ttf" if bold else "consola.ttf", "courbd.ttf" if bold else "cour.ttf"]
    elif bold:
        candidates = ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"]
    else:
        candidates = ["segoeui.ttf", "arial.ttf", "calibri.ttf"]

    for name in candidates:
        p = win_fonts / name
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Word-wrap text to fit within max_width pixels."""
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def capture_dashboard_screenshots(out_dir: Path) -> dict[str, Path]:
    """Capture live interactive states of dashboard_preview/index.html via headless Edge."""
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1600,900")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--force-device-scale-factor=1")

    driver = webdriver.Edge(options=opts)
    shots: dict[str, Path] = {}
    try:
        url = (ROOT / "dashboard_preview" / "index.html").as_uri()
        driver.get(url)
        time.sleep(1.2)

        # 1. Overview (All 24h)
        p1 = out_dir / "dash_overview.png"
        driver.save_screenshot(str(p1))
        shots["overview"] = p1

        # 2. Overview filtered to Midnight Edge Window (23:30-00:30)
        Select(driver.find_element(By.ID, "fMidnight")).select_by_value("1")
        time.sleep(0.6)
        p2 = out_dir / "dash_midnight.png"
        driver.save_screenshot(str(p2))
        shots["midnight"] = p2

        # Reset midnight filter, switch to Flagged Transaction View, filter MULTI or R5
        Select(driver.find_element(By.ID, "fMidnight")).select_by_value("ALL")
        driver.find_elements(By.CLASS_NAME, "tab-btn")[1].click()
        time.sleep(0.5)
        Select(driver.find_element(By.ID, "fOutcome")).select_by_value("TP")
        time.sleep(0.5)
        p3 = out_dir / "dash_flagged_table.png"
        driver.save_screenshot(str(p3))
        shots["flagged"] = p3

        # 4. Open Drill-Down Modal on first flagged row
        rows = driver.find_elements(By.CSS_SELECTOR, "#flaggedTableBody tr.clickable-row")
        if rows:
            rows[0].click()
            time.sleep(0.5)
        p4 = out_dir / "dash_modal.png"
        driver.save_screenshot(str(p4))
        shots["modal"] = p4

        # Close modal & switch to Tab 3: Rule Matrix & Data Quality
        driver.execute_script("closeModal();")
        Select(driver.find_element(By.ID, "fOutcome")).select_by_value("ALL")
        driver.find_elements(By.CLASS_NAME, "tab-btn")[2].click()
        time.sleep(0.5)
        p5 = out_dir / "dash_rule_dq.png"
        driver.save_screenshot(str(p5))
        shots["rule_dq"] = p5
    finally:
        driver.quit()

    return shots


def synthesize_narration(scenes: list[dict], audio_dir: Path) -> list[tuple[Path, float]]:
    """Synthesize each scene's narration to WAV using Windows System.Speech."""
    ps_lines = [
        "Add-Type -AssemblyName System.Speech",
        "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer",
        "$synth.Rate = 1",
        "$synth.Volume = 100",
    ]
    wav_paths: list[Path] = []
    for idx, sc in enumerate(scenes):
        wav_path = audio_dir / f"scene_{idx:02d}.wav"
        wav_paths.append(wav_path)
        escaped = sc["narration"].replace("'", "''")
        ps_lines.append(f"$synth.SetOutputToWaveFile('{str(wav_path)}')")
        ps_lines.append(f"$synth.Speak('{escaped}')")
        ps_lines.append("$synth.SetOutputToNull()")

    ps_script = audio_dir / "tts.ps1"
    ps_script.write_text("\n".join(ps_lines), encoding="utf-8")
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps_script)],
        check=True,
    )

    results: list[tuple[Path, float]] = []
    for wp in wav_paths:
        with wave.open(str(wp), "rb") as w:
            dur = w.getnframes() / float(w.getframerate())
        results.append((wp, dur))
    return results


def draw_header(draw: ImageDraw.ImageDraw, title: str, subtitle: str, step_badge: str) -> None:
    """Draw uniform top banner bar for slides."""
    draw.rectangle([(0, 0), (WIDTH, 96)], fill=(15, 23, 42))
    draw.rectangle([(0, 92), (WIDTH, 96)], fill=(14, 165, 233))
    f_title = load_font(34, bold=True)
    f_sub = load_font(19)
    f_badge = load_font(17, bold=True)
    draw.text((48, 16), title, font=f_title, fill=(255, 255, 255))
    draw.text((48, 58), subtitle, font=f_sub, fill=(148, 163, 184))

    bbox = draw.textbbox((0, 0), step_badge, font=f_badge)
    bw = (bbox[2] - bbox[0]) + 32
    bx = WIDTH - bw - 48
    draw.rounded_rectangle([(bx, 26), (bx + bw, 66)], radius=18, fill=(30, 58, 138), outline=(56, 189, 248), width=2)
    draw.text((bx + 16, 35), step_badge, font=f_badge, fill=(224, 242, 254))


def draw_card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], accent: tuple[int, int, int]) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=14, fill=(255, 255, 255), outline=(226, 232, 240), width=2)
    draw.rectangle([(x1, y1 + 12), (x1 + 7, y2 - 12)], fill=accent)


def paste_fit(canvas: Image.Image, img_path: Path, box: tuple[int, int, int, int], pad: int = 8) -> None:
    """Paste an image scaled proportionally inside box with subtle border."""
    x1, y1, x2, y2 = box
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=12, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    src = Image.open(img_path).convert("RGB")
    avail_w = (x2 - x1) - 2 * pad
    avail_h = (y2 - y1) - 2 * pad
    scale = min(avail_w / src.width, avail_h / src.height)
    nw, nh = int(src.width * scale), int(src.height * scale)
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    px = x1 + (x2 - x1 - nw) // 2
    py = y1 + (y2 - y1 - nh) // 2
    canvas.paste(resized, (px, py))


def build_slide_title() -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (241, 245, 249))
    draw = ImageDraw.Draw(img)
    # Full dark hero background for Slide 1
    draw.rectangle([(0, 0), (WIDTH, HEIGHT)], fill=(15, 23, 42))
    draw.rectangle([(0, 0), (WIDTH, 8)], fill=(56, 189, 248))

    f_tag = load_font(20, bold=True)
    f_h1 = load_font(52, bold=True)
    f_sub = load_font(26)
    f_k_lbl = load_font(18, bold=True)
    f_k_val = load_font(38, bold=True)
    f_k_sub = load_font(17)
    f_b = load_font(22)

    draw.rounded_rectangle([(80, 72), (500, 114)], radius=20, fill=(30, 58, 138), outline=(56, 189, 248), width=2)
    draw.text((104, 81), "BANKING & FINANCE ANALYTICS", font=f_tag, fill=(186, 230, 253))

    draw.text((80, 145), "Credit Card Transaction &", font=f_h1, fill=(255, 255, 255))
    draw.text((80, 210), "Fraud Pattern Analysis", font=f_h1, fill=(56, 189, 248))
    draw.text(
        (80, 290),
        "Python Outlier & Rule Engine  |  Oracle SQL Window Functions  |  Power BI Star Schema",
        font=f_sub,
        fill=(203, 213, 225),
    )

    kpis = [
        ("CLEAN TRANSACTIONS", "50,038", "From 50,395 raw ($14.66M)", (56, 189, 248)),
        ("CLASS IMBALANCE", "61.55 : 1", "800 labelled frauds (1.60%)", (244, 63, 94)),
        ("COMBINED RECALL", "96.63%", "773 / 800 frauds caught", (16, 185, 129)),
        ("PREVENTED LOSS", "$1.09M", "98.41% of gross fraud $", (245, 158, 11)),
    ]
    cw = 335
    gap = 33
    for i, (lbl, val, sub, col) in enumerate(kpis):
        x1 = 80 + i * (cw + gap)
        y1, y2 = 385, 555
        draw.rounded_rectangle([(x1, y1), (x1 + cw, y2)], radius=14, fill=(30, 41, 59), outline=(51, 65, 85), width=2)
        draw.rectangle([(x1, y1), (x1 + cw, y1 + 6)], fill=col)
        draw.text((x1 + 24, y1 + 26), lbl, font=f_k_lbl, fill=(148, 163, 184))
        draw.text((x1 + 24, y1 + 62), val, font=f_k_val, fill=(255, 255, 255))
        draw.text((x1 + 24, y1 + 122), sub, font=f_k_sub, fill=(203, 213, 225))

    bullets = [
        "1. Severe 61.55:1 class imbalance evaluated via Precision, Recall, F1, and Prevented Fraud ($)",
        "2. Deduplication of 179 exact retries & 118 double-taps + 45 invalid '24:00:00' midnight fixes",
        "3. Five complementary rules (R1-R5) plus Two-Tier Triage (ANY_RULE vs MULTI_RULE 96.94% precision)",
    ]
    draw.rounded_rectangle([(80, 600), (1520, 790)], radius=14, fill=(23, 37, 84), outline=(59, 130, 246), width=1)
    for j, b in enumerate(bullets):
        draw.text((112, 626 + j * 50), b, font=f_b, fill=(226, 232, 240))

    return img


def build_slide_star_schema() -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (241, 245, 249))
    draw = ImageDraw.Draw(img)
    draw_header(
        draw,
        "Oracle SQL Star Schema & Pipeline Architecture",
        "Normalized Dimensional Model (FACT_TRANSACTIONS, FACT_FRAUD_FLAGS, and 4 Dimensions)",
        "SCENE 2 / 6",
    )
    paste_fit(img, ROOT / "docs" / "images" / "star_schema_er.png", (48, 120, 1080, 810), pad=12)

    draw_card(draw, (1105, 120, 1552, 810), (2, 132, 199))
    f_h = load_font(24, bold=True)
    f_p = load_font(19)
    draw.text((1135, 146), "Warehouse Design", font=f_h, fill=(15, 23, 42))
    notes = [
        ("FACT_TRANSACTIONS", "50,038 clean rows with precomputed 10m/1h velocity, Haversine km, Z-scores, and R1-R5 flags."),
        ("FACT_FRAUD_FLAGS", "Bridge table enabling rule-level slicing (R1-R5) in Power BI without double-counting spend."),
        ("Dimensions", "DIM_CARDHOLDER (2,500 cards), DIM_MERCHANT (350 MCCs), DIM_DATE (91 days), DIM_FRAUD_RULE."),
        ("DQ_AUDIT_LOG", "Captures raw row counts, 24:00:00 fixes, dropped NULLs, and dedup reconciliation."),
    ]
    y = 205
    for title, body in notes:
        draw.text((1135, y), title, font=load_font(20, bold=True), fill=(2, 132, 199))
        y += 30
        for line in wrap_text(draw, body, f_p, 385):
            draw.text((1135, y), line, font=f_p, fill=(51, 65, 85))
            y += 26
        y += 22
    return img


def build_slide_python_dq() -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (241, 245, 249))
    draw = ImageDraw.Draw(img)
    draw_header(
        draw,
        "Python Data Cleaning, Midnight Fixes & 5 Fraud Rules",
        "fraud_cleaning_and_rules.py  |  Data Quality Audit & Rule Precision/Recall Benchmark",
        "SCENE 3 / 6",
    )
    paste_fit(img, ROOT / "docs" / "images" / "fraud_analysis_charts.png", (610, 120, 1552, 810), pad=10)

    draw_card(draw, (48, 120, 585, 455), (225, 29, 72))
    draw.text((76, 142), "Data Quality Remediation Funnel", font=load_font(22, bold=True), fill=(15, 23, 42))
    dq_rows = [
        ("Raw Transactions Ingested", "50,395"),
        ("Channel Casing Normalized", "200 fixed"),
        ("'24:00:00' Midnight Rollovers", "45 fixed"),
        ("NULL / Non-Positive Amounts", "-60 dropped"),
        ("Exact Duplicate IDs Removed", "-179 dropped"),
        ("Double-Tap Retries (<=20s)", "-118 dropped"),
        ("Clean Warehouse Fact Rows", "50,038 (100%)"),
    ]
    f_r = load_font(18)
    f_rb = load_font(18, bold=True)
    for i, (k, v) in enumerate(dq_rows):
        ry = 188 + i * 36
        draw.text((76, ry), k, font=f_rb if i in (0, 6) else f_r, fill=(30, 41, 59))
        draw.text((415, ry), v, font=f_rb, fill=(5, 150, 105) if i == 6 else (225, 29, 72) if "-" in v else (2, 132, 199))

    draw_card(draw, (48, 475, 585, 810), (15, 118, 110))
    draw.text((76, 496), "5 Complementary Rules (R1-R5)", font=load_font(22, bold=True), fill=(15, 23, 42))
    rules = [
        "R1: Spend Z-Score >= 3.2 or MCC MAD >= 5.5 (P: 38.4%, R: 41.6%)",
        "R2: >=3 txns in 10m across midnight (P: 98.9%, R: 11.3%)",
        "R3: Geo-Velocity >500 km in <=60m (P: 32.0%, R: 38.8%)",
        "R4: Midnight High-Value CNP MCC (P: 78.1%, R: 39.1%)",
        "R5: <=$5 Probe + >=$300 Cashout <=15m (P: 100%, R: 26.3%)",
        "ANY_RULE: 2,044 flagged | Recall 96.63% | $1.09M saved",
        "MULTI_RULE (>=2): 392 flagged | Precision 96.94% | 12 FP",
    ]
    for i, r in enumerate(rules):
        draw.text((76, 540 + i * 36), r, font=load_font(16, bold=(i >= 5)), fill=(15, 23, 42) if i >= 5 else (51, 65, 85))
    return img


def build_slide_oracle_sql() -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (241, 245, 249))
    draw = ImageDraw.Draw(img)
    draw_header(
        draw,
        "Oracle SQL Sliding-Window Velocity & Power BI Views",
        "sql/02_etl_load_warehouse.sql  |  03_velocity_and_fraud_queries.sql  |  04_views_for_powerbi.sql",
        "SCENE 4 / 6",
    )

    code_blocks = [
        (
            "1. Cross-Midnight Velocity (RANGE BETWEEN INTERVAL)",
            [
                "COUNT(*) OVER (",
                "    PARTITION BY t.card_id",
                "    ORDER BY t.txn_ts",
                "    RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING",
                "              AND CURRENT ROW",
                ") AS rolling_10m_txns,",
                "-- Captures 23:57 -> 00:02 bursts across day boundary!",
            ],
            (48, 120, 785, 455),
        ),
        (
            "2. Safe '24:00:00' Midnight Rollover in ETL",
            [
                "CASE",
                "  WHEN SUBSTR(TRIM(txn_timestamp_raw), -8) = '24:00:00'",
                "  THEN TO_TIMESTAMP(SUBSTR(TRIM(txn_timestamp_raw),1,10)",
                "       || ' 00:00:00', 'YYYY-MM-DD HH24:MI:SS')",
                "       + INTERVAL '1' DAY",
                "  ELSE TO_TIMESTAMP(TRIM(txn_timestamp_raw),",
                "       'YYYY-MM-DD HH24:MI:SS')",
                "END AS txn_ts",
            ],
            (815, 120, 1552, 455),
        ),
        (
            "3. Card Testing Sequence via LAG() Window",
            [
                "LAG(t.amount) OVER (",
                "    PARTITION BY t.card_id ORDER BY t.txn_ts",
                ") AS prev_amount,",
                "-- Flags <= $5 CNP probe followed within 15 min",
                "-- by >= $300 CNP cashout (100% Precision in R5)",
            ],
            (48, 475, 785, 810),
        ),
        (
            "4. Curated Power BI Views (04_views_for_powerbi.sql)",
            [
                "VW_PBI_TRANSACTION_FACT     -- Denormalized star join",
                "VW_PBI_FLAGGED_TRANSACTIONS -- Triage tier + drill-down",
                "VW_PBI_RULE_PERFORMANCE     -- SQL Precision/Recall/F1",
                "VW_PBI_DAILY_KPI_TREND      -- 90-day daily fraud series",
                "VW_PBI_HOURLY_MIDNIGHT_PROFILE -- 23:30-00:30 surge",
            ],
            (815, 475, 1552, 810),
        ),
    ]

    f_head = load_font(21, bold=True)
    f_code = load_font(18, mono=True)
    for title, lines, (x1, y1, x2, y2) in code_blocks:
        draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=14, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
        draw.text((x1 + 24, y1 + 18), title, font=f_head, fill=(56, 189, 248))
        draw.line([(x1 + 24, y1 + 54), (x2 - 24, y1 + 54)], fill=(51, 65, 85), width=1)
        for i, ln in enumerate(lines):
            col = (148, 163, 184) if ln.strip().startswith("--") else (226, 232, 240)
            draw.text((x1 + 24, y1 + 74 + i * 31), ln, font=f_code, fill=col)
    return img


def build_slide_dashboard(title: str, subtitle: str, badge: str, shot_path: Path, callout: str) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), (241, 245, 249))
    draw = ImageDraw.Draw(img)
    draw_header(draw, title, subtitle, badge)
    paste_fit(img, shot_path, (48, 112, 1552, 772), pad=6)

    draw.rounded_rectangle([(48, 782), (1552, 828)], radius=10, fill=(30, 41, 59))
    draw.text((70, 794), callout, font=load_font(19, bold=True), fill=(224, 242, 254))
    return img


def add_subtitle_bar(frame: Image.Image, subtitle: str, progress: float) -> np.ndarray:
    """Overlay clean bottom caption bar and progress indicator, returning BGR ndarray for OpenCV."""
    out = frame.copy()
    draw = ImageDraw.Draw(out)
    draw.rectangle([(0, HEIGHT - 58), (WIDTH, HEIGHT)], fill=(15, 23, 42))
    draw.rectangle([(0, HEIGHT - 58), (int(WIDTH * progress), HEIGHT - 54)], fill=(56, 189, 248))
    f_sub = load_font(18)
    draw.text((40, HEIGHT - 42), subtitle, font=f_sub, fill=(241, 245, 249))
    rgb = np.array(out)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def main() -> None:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        shots = capture_dashboard_screenshots(tmp_path)

        scenes = [
            {
                "img": build_slide_title(),
                "caption": "Credit Card Fraud Analytics: 50,038 clean transactions, 61.55:1 imbalance, 96.63% fraud recall.",
                "narration": (
                    "Welcome to the Credit Card Transaction and Fraud Pattern Analysis project built with Python, "
                    "Oracle SQL, and Power BI. Across 50,038 cleaned transactions and 14.66 million dollars in spend, "
                    "only 1.6 percent are labelled fraud, creating a severe 61.5 to 1 class imbalance while exposing "
                    "over 1.1 million dollars in gross fraud risk."
                ),
            },
            {
                "img": build_slide_star_schema(),
                "caption": "Star Schema: FACT_TRANSACTIONS, FACT_FRAUD_FLAGS bridge, and 4 conformed dimensions.",
                "narration": (
                    "On the data warehouse layer, we designed a normalized Oracle Star Schema centered on "
                    "FACT_TRANSACTIONS and a FACT_FRAUD_FLAGS bridge table joined to cardholder, merchant, date, "
                    "and fraud rule dimensions. This ensures Power BI slicers filter seamlessly without double-counting spend."
                ),
            },
            {
                "img": build_slide_python_dq(),
                "caption": "Python pipeline remediates 357 bad/duplicate rows, 45 '24:00:00' timestamps, and scores R1-R5.",
                "narration": (
                    "In Python, our cleaning script fixes 200 channel casing issues, rolls 45 invalid 24:00:00 "
                    "midnight timestamps forward to the next day, drops 60 null or negative amounts, and removes "
                    "179 exact duplicates plus 118 double-tap retries within 20 seconds. Five complementary fraud rules "
                    "then achieve 96.63 percent combined recall and prevent 1.09 million dollars in fraud loss."
                ),
            },
            {
                "img": build_slide_oracle_sql(),
                "caption": "Oracle SQL uses RANGE BETWEEN INTERVAL for cross-midnight bursts and LAG/LEAD for card testing.",
                "narration": (
                    "In Oracle SQL, instead of grouping by calendar date—which breaks bursts crossing midnight—we use "
                    "continuous TIMESTAMP windows with RANGE BETWEEN INTERVAL 10 MINUTE PRECEDING, alongside LAG "
                    "for impossible geo-velocity and card-testing sequences, feeding five curated Power BI views."
                ),
            },
            {
                "img": build_slide_dashboard(
                    "Interactive Dashboard — Executive Overview (All 24 Hours)",
                    "Power BI Model Preview (dashboard_preview/index.html)  |  Live Slicers & KPI Cards",
                    "SCENE 5A / 6",
                    shots["overview"],
                    "Overview: 50,038 txns | 2,044 flagged vs 800 labelled | Precision 37.82% | Recall 96.63% | $1,086,370 prevented.",
                ),
                "caption": "Live Dashboard: Executive Overview comparing 2,044 flagged alerts against 800 labelled frauds.",
                "narration": (
                    "Here is the live interactive dashboard built alongside our Power BI PBIP semantic model. "
                    "At the top, slicers control channel, card tier, merchant category, rule code, and time window, "
                    "updating precision, recall, and prevented fraud loss KPIs in real time."
                ),
            },
            {
                "img": build_slide_dashboard(
                    "Midnight Edge Window Slice (23:30 - 00:30)",
                    "Cross-Midnight Surge Analysis  |  Fraud Rate Jumps from 1.60% Baseline to 24.56%",
                    "SCENE 5B / 6",
                    shots["midnight"],
                    "Midnight Edge Slice: 847 transactions | 208 frauds (24.56% fraud rate) | Recall 89.42% | Precision 84.55%.",
                ),
                "caption": "Midnight Edge Slicer active: fraud rate surges 15x to 24.56% with 89.42% recall.",
                "narration": (
                    "When we filter to the midnight edge window from 23:30 to 00:30, fraud incidence surges to "
                    "24.56 percent—over 15 times the baseline—and our rules maintain 89.42 percent recall with 84.55 percent precision."
                ),
            },
            {
                "img": build_slide_dashboard(
                    "Flagged Transaction Investigation Grid & Drill-Down",
                    "Analysts Inspect Velocity, Geo-Distance, Z-Score, and Labelled Fraud Ground Truth",
                    "SCENE 6A / 6",
                    shots["modal"],
                    "Drill-Down Modal: Inspect per-transaction 10m velocity, Haversine distance, risk score, and TP/FP/FN outcome.",
                ),
                "caption": "Flagged-Transaction View: clicking any row opens full telemetry drill-down for analyst triage.",
                "narration": (
                    "Switching to the Flagged Transaction View, fraud analysts can search and filter true positives, "
                    "false positives, or missed cases, and click any transaction to open the drill-down modal showing "
                    "10-minute velocity, travel distance, and triggered rule weights."
                ),
            },
            {
                "img": build_slide_dashboard(
                    "Rule Confusion Matrix, Two-Tier Triage & Data Quality Audit",
                    "MULTI_RULE Auto-Block (96.94% Precision, 12 FP) + Single-Rule 2FA Step-Up (96.63% Recall)",
                    "SCENE 6B / 6",
                    shots["rule_dq"],
                    "Deployment Strategy: Route MULTI_RULE (>=2) to auto-block and single-rule alerts to 2FA step-up.",
                ),
                "caption": "Summary: Two-tier triage stops 98.41% of fraud dollars while minimizing false-decline friction.",
                "narration": (
                    "Finally, the Rule Matrix and Data Quality tab validates our deployment strategy: routing high-confidence "
                    "multi-rule alerts at 96.94 percent precision to auto-block, and single-rule triggers to step-up "
                    "authentication. Thank you for watching."
                ),
            },
        ]

        audio_info = synthesize_narration(scenes, tmp_path)

        raw_video = tmp_path / "video_only.mp4"
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(raw_video), fourcc, FPS, (WIDTH, HEIGHT))

        total_frames = sum(max(1, int(round((dur + 0.6) * FPS))) for _, dur in audio_info)
        written_frames = 0
        prev_bgr: np.ndarray | None = None

        # Concatenate audio with exact 0.6s silence padding per scene so A/V stay locked
        concat_wav = tmp_path / "full_audio.wav"
        with wave.open(str(audio_info[0][0]), "rb") as w0:
            params = w0.getparams()
            sample_rate = w0.getframerate()
            sampwidth = w0.getsampwidth()
            nchannels = w0.getnchannels()

        with wave.open(str(concat_wav), "wb") as out_w:
            out_w.setnchannels(nchannels)
            out_w.setsampwidth(sampwidth)
            out_w.setframerate(sample_rate)

            for idx, (sc, (wav_p, dur)) in enumerate(zip(scenes, audio_info)):
                scene_frames = max(1, int(round((dur + 0.6) * FPS)))
                exact_audio_samples = int(round((scene_frames / float(FPS)) * sample_rate))

                with wave.open(str(wav_p), "rb") as in_w:
                    pcm = in_w.readframes(in_w.getnframes())
                frame_bytes = sampwidth * nchannels
                cur_samples = len(pcm) // frame_bytes
                if cur_samples < exact_audio_samples:
                    pcm += b"\x00" * ((exact_audio_samples - cur_samples) * frame_bytes)
                else:
                    pcm = pcm[: exact_audio_samples * frame_bytes]
                out_w.writeframes(pcm)

                fade_frames = min(10, scene_frames // 4)
                for f in range(scene_frames):
                    progress = (written_frames + f + 1) / float(total_frames)
                    cur_bgr = add_subtitle_bar(sc["img"], sc["caption"], progress)
                    if prev_bgr is not None and f < fade_frames:
                        alpha = (f + 1) / float(fade_frames + 1)
                        blended = cv2.addWeighted(prev_bgr, 1.0 - alpha, cur_bgr, alpha, 0.0)
                        writer.write(blended)
                    else:
                        writer.write(cur_bgr)
                prev_bgr = cur_bgr
                written_frames += scene_frames

        writer.release()

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i",
                str(raw_video),
                "-i",
                str(concat_wav),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-preset",
                "medium",
                "-crf",
                "21",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-movflags",
                "+faststart",
                "-shortest",
                str(OUTPUT_MP4),
            ],
            check=True,
        )
        print(f"Demo video generated: {OUTPUT_MP4} ({OUTPUT_MP4.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
