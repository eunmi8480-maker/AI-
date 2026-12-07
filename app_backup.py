from pathlib import Path
from datetime import datetime, timezone, timedelta
import base64
import json
import io
import re
import zipfile
from decimal import Decimal, ROUND_HALF_UP

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import requests
from bs4 import BeautifulSoup

import kepco_collect
import kepco_hwp
import kepco_images
from data_services import (
    fetch_keywords,
    fetch_headlines,
    error_message,
)


# ==================================================
# 1. 기본 설정
# ==================================================
st.set_page_config(
    page_title="AI 큐레이터 | 일일브리핑",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
WEEKDAYS = "월화수목금토일"

HTML_CANDIDATES = [
    BASE_DIR / "briefing.html",
    BASE_DIR / "일일브리핑_통합작성기.html",
    BASE_DIR / "조간브리핑_통합작성기_서버연결.html",
    BASE_DIR / "조간브리핑_통합작성기.html",
    BASE_DIR / "완성본_조간브리핑_통합작성기.html",
    BASE_DIR / "조간브리핑_통합편집_130836.html",
]

HTML_PATH = next(
    (path for path in HTML_CANDIDATES if path.is_file()),
    None,
)

LOGO_PATH = BASE_DIR / "ai_curator_logo.png"

# 한국전력공사 자동보고서 프로그램(Windows용) 압축 파일
KEPCO_ZIP_PATH = BASE_DIR / "KepcoReport_v6.zip"
KEPCO_GUIDE_NAME = "KepcoReport_v6/사용방법.txt"

if "page" not in st.session_state:
    st.session_state.page = "home"

if "eff_subtab" not in st.session_state:
    st.session_state.eff_subtab = "monitoring"

if "sum_subtab" not in st.session_state:
    st.session_state.sum_subtab = "mss"


def goseong_contents(rows):
    """지역별로 기사를 모으고 지역과 기사 모두 원본의 등장 순서를 유지한다."""
    headers = ("지역", "매체명", "기사제목")
    groups = {}
    columns = None
    for number, row in enumerate(rows, 1):
        values = [str(value).strip() if value is not None else "" for value in row]
        normalized = ["".join(value.split()) for value in values]
        if all(header in normalized for header in headers):
            columns = [normalized.index(header) for header in headers]
            continue
        if columns is None:
            continue
        region, media, title = (values[i] if i < len(values) else "" for i in columns)
        if not any((region, media, title)):
            continue
        if not all((region, media, title)):
            raise ValueError(f"{number}행의 지역, 매체명, 기사제목 중 빈 칸이 있습니다. 원본에서 채워 주세요.")
        groups.setdefault(region, []).append(f"▸ {media} = {title}")
    if columns is None:
        raise ValueError("선택한 시트에서 지역, 매체명, 기사제목이 함께 있는 제목 행을 찾을 수 없습니다.")
    if not groups:
        raise ValueError("제목 행 아래에 기사가 없습니다.")
    return groups


def goseong_excel(groups):
    from openpyxl import Workbook
