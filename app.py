# 9. 요약 (중기부 조간 요약 포함)
# ==================================================
elif st.session_state.page == "summary":
    with st.container(key="editor_page_container"):
        col_nav1, col_nav2 = st.columns([8, 2])
        with col_nav1:
            st.markdown(f'<div class="brief-nav" style="padding: 25px 0 25px 32px;">{logo_html}</div>', unsafe_allow_html=True)
        with col_nav2:
            st.markdown('<div style="padding: 26px 32px 0 0; text-align: right;">', unsafe_allow_html=True)
            st.button("← 홈으로", key="sum_home", on_click=go_home)
            st.markdown('</div>', unsafe_allow_html=True)

        with st.container(key="sum_subtabs"):
            sc1, sc2 = st.columns(2)

            with sc1:
                st.button(
                    "1. 중기부 조간 요약",
                    key="sum_sub1",
                    on_click=lambda: set_sum_subtab("mss"),
                    use_container_width=True,
                )
            with sc2:
                st.button(
                    "2. 문체부 조간 요약",
                    key="sum_sub2",
                    on_click=lambda: set_sum_subtab("mcst"),
                    use_container_width=True,
                )

        current_sum_sub = st.session_state.get("sum_subtab", "mss")

        if current_sum_sub == "mss":
            st.markdown(
                """
                <div class="sub-page-container">
                    <h2>🏢 1. 중기부 조간 요약 (맞춤 양식 변환)</h2>
                    <p>데이터 파일을 업로드하시면 요청하신 보도 양식에 맞춘 TXT 요약본으로 자동 변환해 드립니다.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.container():
                st.markdown("### 📂 조간 데이터 파일 업로드")
                uploaded_macro_file = st.file_uploader(
                    "중기부 조간 데이터 파일 (.xlsx, .xls)",
                    type=["xlsx", "xls"],
                    key="mss_uploader"
                )

                if uploaded_macro_file is not None:
                    try:
                        excel_file = pd.ExcelFile(uploaded_macro_file)
                        sheet_names = excel_file.sheet_names
                        df_mss = pd.read_excel(uploaded_macro_file, sheet_name=sheet_names[0])

                        st.success(f"데이터 로드 성공! (총 {len(df_mss)}행 감지)")

                        with st.expander("업로드된 데이터 미리보기"):
                            st.dataframe(df_mss.head())

                        if st.button("🚀 요청 양식으로 TXT 변환", key="run_mss_python", type="primary"):
                            with st.spinner("요청하신 양식에 맞춰 변환 중..."):

                                # 실제 엑셀 열 이름 기준으로 기사와 URL을 매칭합니다.
                                cleaned_df = df_mss.dropna(how="all").fillna("")
                                cleaned_df.columns = [str(c).strip() for c in cleaned_df.columns]
                                required = ["기사 제목", "매체명"]
                                missing = [c for c in required if c not in cleaned_df.columns]
                                if missing:
                                    raise ValueError(f"필수 열이 없습니다: {', '.join(missing)}")

                                txt_lines = [f"< {today_title()}, 조간 주요 보도 >\n\n"]
                                for _, row in cleaned_df.iterrows():
                                    title = str(row.get("기사 제목", "")).strip()
                                    press = str(row.get("매체명", "")).strip()
                                    if not title:
                                        continue
                                    if title.startswith("■"):
                                        txt_lines.append(f"{title}\n\n")
                                        continue
                                    if not press:
                                        continue

                                    naver_url = str(row.get("Naver수집URL", "")).strip()
                                    original_url = str(row.get("기사URL", "")).strip()
                                    url = next((u for u in (naver_url, original_url)
                                                if u.startswith(("https://", "http://"))), "")
                                    txt_lines.append(f"ㅇ {press}, {title}\n")
                                    if url:
                                        txt_lines.append(f"{url}\n")
                                    txt_lines.append("\n")

                                text_content = "".join(txt_lines)

                            st.success("양식 변환이 완료되었습니다!")
                            st.text_area("변환된 텍스트 미리보기", text_content, height=350, key="mss_preview")

                            st.download_button(
                                label="📥 양식 맞춤 텍스트 파일 다운로드 (.txt)",
                                data=text_content.encode("utf-8-sig"),
                                file_name="중기부_조간요약_양식적용.txt",
                                mime="text/plain",
                                key="download_mss_txt"
                            )

                            try:
                                st.download_button(
                                    label="🖼️ 이미지 파일 다운로드 (.jpg)",
                                    data=text_to_jpg(text_content),
                                    file_name="중기부_조간요약_양식적용.jpg",
                                    mime="image/jpeg",
                                    key="download_mss_jpg"
                                )
                            except Exception as exc:
                                st.warning(f"이미지(JPG) 변환에 실패했습니다: {exc}")

                    except Exception as exc:
                        st.error(f"데이터를 처리하는 도중 오류가 발생했습니다: {exc}")

        elif current_sum_sub == "mcst":
            st.markdown(
                """
                <div class="sub-page-container">
                    <h2>🏛️ 2. 문체부 조간 요약</h2>
                    <p>문화체육관광부 관련 조간 뉴스 및 주요 동향 요약 공간입니다.</p>
                </div>
