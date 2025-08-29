#######################
# Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px
import os
from typing import Optional

#######################
# Page configuration
st.set_page_config(
    page_title="US Population Dashboard",
    page_icon="🏂",
    layout="wide",
    initial_sidebar_state="expanded")

alt.themes.enable("default")

#######################
# CSS styling
st.markdown("""
<style>

[data-testid="block-container"] {
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 1rem;
    padding-bottom: 0rem;
    margin-bottom: -7rem;
}

[data-testid="stVerticalBlock"] {
    padding-left: 0rem;
    padding-right: 0rem;
}

/* metric 카드 가독성 개선: 흰 배경 */
[data-testid="stMetric"] {
    background-color: #ffffff;
    color: #111111;
    text-align: center;
    padding: 15px 0;
    border-radius: 10px;
    border: 1px solid #e5e5e5;
    box-shadow: 0px 2px 5px rgba(0,0,0,0.06);
}

[data-testid="stMetricLabel"] {
  display: flex;
  justify-content: center;
  align-items: center;
  font-weight: 600;
}

[data-testid="stMetricDeltaIcon-Up"] {
    position: relative;
    left: 38%;
    -webkit-transform: translateX(-50%);
    -ms-transform: translateX(-50%);
    transform: translateX(-50%);
}

[data-testid="stMetricDeltaIcon-Down"] {
    position: relative;
    left: 38%;
    -webkit-transform: translateX(-50%);
    -ms-transform: translateX(-50%);
    transform: translateX(-50%);
}

</style>
""", unsafe_allow_html=True)

#######################
# Robust data loader
def load_excel(path_xlsx: str, fallback_csv: Optional[str] = None) -> pd.DataFrame:
    try:
        return pd.read_excel(path_xlsx, engine="openpyxl")
    except Exception as e:
        st.error(f"데이터 로딩 오류: {e}")
        if fallback_csv and os.path.exists(fallback_csv):
            st.info("대안으로 CSV를 불러옵니다.")
            return pd.read_csv(fallback_csv, encoding="utf-8-sig")
        st.stop()

#######################
# Load data
xlsx_path = '2025.7월_10개 관심집단 수.xlsx'
df_reshaped = load_excel(xlsx_path, fallback_csv="2025.7월_10개 관심집단 수.csv")

#######################
# Sidebar
with st.sidebar:
    st.title("📊 서울 관심집단 대시보드")

    # 기본/관심지표 컬럼 구분
    base_cols = ["행정동코드", "자치구", "행정동명", "성별", "연령대", "총인구", "1인가구수"]
    interest_cols = [c for c in df_reshaped.columns if c not in base_cols] if isinstance(df_reshaped, pd.DataFrame) else []

    # 자치구 선택
    gu_options = sorted(df_reshaped["자치구"].dropna().unique()) if "자치구" in df_reshaped else []
    selected_gu = st.multiselect("자치구 선택", gu_options, default=gu_options)

    # 행정동 선택 (자치구 필터 반영)
    if "자치구" in df_reshaped and "행정동명" in df_reshaped:
        _tmp = df_reshaped[df_reshaped["자치구"].isin(selected_gu)] if selected_gu else df_reshaped
        dong_options = sorted(_tmp["행정동명"].dropna().unique())
    else:
        dong_options = []
    selected_dong = st.multiselect("행정동 선택", dong_options, default=dong_options)

    # 성별 선택 (데이터 값 그대로 노출: 예) 1/2 또는 male/female)
    sex_options = sorted(df_reshaped["성별"].dropna().unique()) if "성별" in df_reshaped else []
    selected_sex = st.multiselect("성별 선택", sex_options, default=sex_options)

    # 연령대 범위 선택 (정수화 후 범위 슬라이더)
    if "연령대" in df_reshaped:
        ages = pd.to_numeric(df_reshaped["연령대"], errors="coerce").dropna()
        if not ages.empty:
            min_age, max_age = int(ages.min()), int(ages.max())
            age_range = st.slider("연령대 선택", min_value=min_age, max_value=max_age,
                                  value=(min_age, max_age), step=5)
        else:
            age_range = None
    else:
        age_range = None

    # 관심지표 선택 (10개 관심집단 중에서)
    selected_metric = st.selectbox(
        "관심지표 선택",
        interest_cols if interest_cols else ["(지표 없음)"]
    )

    # 집계 단위: 자치구/행정동
    agg_level = st.radio("집계 단위", options=["자치구", "행정동"], horizontal=True)

    # 값 표현 방식: 비율(%) 또는 원값
    view_as_ratio = st.checkbox("총인구 대비 비율(%)로 보기", value=True)

    # 차트 색상 테마
    theme_filter = st.selectbox(
        "차트 색상 테마",
        options=["blues", "viridis", "plasma", "magma", "inferno"],
        index=0
    )

    # 선택 요약
    st.markdown("---")
    st.caption("현재 선택 요약")
    st.write({
        "자치구": selected_gu[:5] + (["…"] if len(selected_gu) > 5 else []),
        "행정동": selected_dong[:5] + (["…"] if len(selected_dong) > 5 else []),
        "성별": selected_sex,
        "연령대": age_range if age_range else "전체",
        "지표": selected_metric,
        "집계": agg_level,
        "표현": "비율(%)" if view_as_ratio else "원값",
        "테마": theme_filter
    })

#######################
# Dashboard Main Panel
col = st.columns((1.5, 4.5, 2), gap='medium')

#######################
# col[0] : 요약 지표
with col[0]:
    st.markdown("### 📊 요약 지표")

    # 데이터 필터링
    df_filtered = df_reshaped.copy()
    if selected_gu:
        df_filtered = df_filtered[df_filtered["자치구"].isin(selected_gu)]
    if selected_dong:
        df_filtered = df_filtered[df_filtered["행정동명"].isin(selected_dong)]
    if selected_sex:
        df_filtered = df_filtered[df_filtered["성별"].isin(selected_sex)]
    if age_range:
        df_filtered = df_filtered[
            (df_filtered["연령대"] >= age_range[0]) &
            (df_filtered["연령대"] <= age_range[1])
        ]

    if df_filtered.empty:
        st.warning("선택한 조건에 해당하는 데이터가 없습니다.")
    else:
        total_pop = df_filtered["총인구"].sum() if "총인구" in df_filtered else 0
        single_house = df_filtered["1인가구수"].sum() if "1인가구수" in df_filtered else 0
        single_ratio = (single_house / total_pop * 100) if total_pop > 0 else 0
        avg_age = df_filtered["연령대"].mean() if "연령대" in df_filtered else 0
        metric_value = df_filtered[selected_metric].sum() if selected_metric in df_filtered else 0

        st.metric("총인구", f"{int(total_pop):,} 명")
        st.metric("1인가구 비율", f"{single_ratio:.1f} %")
        st.metric("평균 연령대", f"{avg_age:.1f} 세")
        st.metric(f"{selected_metric} 총합", f"{metric_value:.1f}")

        st.markdown("---")

        # 성별 분포
        if "성별" in df_filtered and "총인구" in df_filtered:
            st.markdown("#### 성별별 인구 분포")
            sex_dist = df_filtered.groupby("성별")["총인구"].sum().reset_index()
            if not sex_dist.empty:
                fig_sex = px.pie(
                    sex_dist,
                    names="성별",
                    values="총인구",
                    hole=0.5,
                    color="성별",
                    color_discrete_sequence=px.colors.sequential.Blues
                )
                st.plotly_chart(fig_sex, use_container_width=True)

        # 연령대 분포
        if "연령대" in df_filtered and "총인구" in df_filtered:
            st.markdown("#### 연령대별 인구 분포")
            age_dist = df_filtered.groupby("연령대")["총인구"].sum().reset_index()
            if not age_dist.empty:
                fig_age = px.pie(
                    age_dist,
                    names="연령대",
                    values="총인구",
                    hole=0.5,
                    color_discrete_sequence=px.colors.sequential.Viridis
                )
                st.plotly_chart(fig_age, use_container_width=True)

#######################
# col[1] : 시각화 (히트맵 + 막대)
with col[1]:
    st.markdown("### 🗺 시각화")

    if df_filtered.empty:
        st.info("시각화를 표시할 데이터가 없습니다. 사이드바 필터를 조정해보세요.")
    else:
        # 히트맵 : 연령대 × (자치구/행정동) 의 선택지표 평균
        try:
            heatmap_data = df_filtered.groupby(["연령대", agg_level])[selected_metric].mean().reset_index()
            fig_heatmap = px.density_heatmap(
                heatmap_data, x=agg_level, y="연령대", z=selected_metric,
                color_continuous_scale=theme_filter, text_auto=".1f"
            )
            fig_heatmap.update_layout(
                xaxis_title=agg_level, yaxis_title="연령대", coloraxis_colorbar=dict(title="지표값")
            )
            st.plotly_chart(fig_heatmap, use_container_width=True)
        except Exception as e:
            st.warning(f"히트맵 생성 중 이슈: {e}")

        st.markdown("---")

        # 막대그래프 : 지역별 선택지표 (비율 옵션 반영)
        try:
            bar_data = df_filtered.groupby(agg_level)[selected_metric].sum().reset_index()
            if view_as_ratio and "총인구" in df_filtered:
                pop_data = df_filtered.groupby(agg_level)["총인구"].sum().reset_index()
                bar_data = bar_data.merge(pop_data, on=agg_level, how="left")
                bar_data["비율(%)"] = bar_data[selected_metric] / bar_data["총인구"] * 100
                y_col = "비율(%)"
            else:
                y_col = selected_metric

            fig_bar = px.bar(
                bar_data,
                x=agg_level,
                y=y_col,
                color=y_col,
                color_continuous_scale=theme_filter,
                text=bar_data[y_col].round(1)
            )
            fig_bar.update_layout(xaxis_title=agg_level, yaxis_title=y_col)
            st.plotly_chart(fig_bar, use_container_width=True)
        except Exception as e:
            st.warning(f"막대그래프 생성 중 이슈: {e}")

#######################
# col[2] : 상세 분석 (Top5 + About)
with col[2]:
    st.markdown("### 📑 상세 분석")

    if df_filtered.empty:
        st.info("상세 분석을 표시할 데이터가 없습니다.")
    else:
        try:
            top_groups = df_filtered.groupby(agg_level)[selected_metric].mean().reset_index()
            top_groups = top_groups.sort_values(selected_metric, ascending=False).head(5)
            st.markdown("#### Top 5 지역 (평균 지표)")
            st.table(top_groups)
        except Exception as e:
            st.warning(f"Top 5 산출 중 이슈: {e}")

    st.markdown("---")

    with st.expander("ℹ️ About this dashboard"):
        st.markdown("""
        **데이터 출처:** 2025년 7월, 서울시 관심집단 데이터  
        **지표 설명:**  
        - `총인구`: 해당 행정동/구의 총 인구  
        - `1인가구수`: 1인 가구 수  
        - 관심지표(10개): 커뮤니케이션, 외출패턴, 서비스 이용, 재정 관심 등  

        **대시보드 목적:**  
        - 자치구·행정동별 관심집단 특성을 시각화  
        - 정책/서비스 타겟팅을 위한 데이터 기반 분석  
        """)
