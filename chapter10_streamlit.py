import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="나의 캠퍼스 포트폴리오",
    page_icon="🧭",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2rem; padding-bottom: 3rem;}
    .hero {
        padding: 2rem 2.4rem;
        border-radius: 24px;
        background: linear-gradient(125deg, #183153 0%, #275d78 52%, #3b8d86 100%);
        color: white;
        margin-bottom: 1.35rem;
        box-shadow: 0 16px 38px rgba(24, 49, 83, .18);
    }
    .hero .eyebrow {font-size: .82rem; letter-spacing: .16em; font-weight: 800; opacity: .84;}
    .hero h1 {color: white; font-size: 2.4rem; line-height: 1.18; margin: .45rem 0;}
    .hero p {font-size: 1.03rem; margin: .6rem 0 0; opacity: .94;}
    .profile-card {
        padding: 1.35rem 1.45rem;
        border: 1px solid rgba(128, 128, 128, .24);
        border-radius: 18px;
        min-height: 168px;
    }
    .profile-card h3 {margin-top: 0; color: #2d7f7a;}
    .tag {
        display: inline-block; padding: .28rem .62rem; margin: .14rem .1rem;
        border-radius: 999px; background: rgba(45, 127, 122, .14); color: #2d7f7a;
        font-size: .84rem; font-weight: 700;
    }
    .schedule-note {
        padding: .75rem 1rem; border-radius: 12px;
        border-left: 4px solid #ef6a5b; background: rgba(239, 106, 91, .10);
    }
    div[data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.22); padding: .8rem 1rem; border-radius: 14px;}
    </style>
    <div class="hero">
      <div class="eyebrow">CHAPTER 10 · STREAMLIT PORTFOLIO</div>
      <h1>나의 캠퍼스 포트폴리오</h1>
      <p>자기소개, 수업시간표, 가보고 싶은 장소를 한 페이지에 담았습니다.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

intro_tab, schedule_tab, map_tab = st.tabs(
    ["👋 자기소개", "🗓️ 수업시간표", "📍 가보고 싶은 장소"]
)

with intro_tab:
    st.subheader("안녕하세요, Lee Jichan입니다")
    st.caption("배운 것을 실제 생활에 연결하는 과정을 좋아하는 학생입니다.")

    left, middle, right = st.columns(3, gap="large")
    with left:
        st.markdown(
            """
            <div class="profile-card">
              <h3>ABOUT ME</h3>
              <p><b>관심 분야</b><br>컴퓨팅 · 데이터 · 창의적 문제 해결</p>
              <p><b>나의 한마디</b><br>작은 아이디어를 직접 작동하는 결과물로 만들고 싶습니다.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with middle:
        st.markdown(
            """
            <div class="profile-card">
              <h3>STRENGTHS</h3>
              <span class="tag">호기심</span>
              <span class="tag">꾸준함</span>
              <span class="tag">문제 해결</span>
              <span class="tag">협업</span>
              <p style="margin-top:1rem">모르는 것을 질문하고, 시행착오를 기록하며 끝까지 개선합니다.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            """
            <div class="profile-card">
              <h3>GOAL</h3>
              <p><b>이번 학기 목표</b><br>Python과 Streamlit으로 다른 사람에게 도움이 되는 앱 만들기</p>
              <p><b>앞으로의 방향</b><br>데이터를 이해하기 쉬운 화면과 이야기로 전달하기</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    st.subheader("이번 수업에서 키우고 싶은 역량")
    skill_col, message_col = st.columns([1.1, 1], gap="large")
    with skill_col:
        skill_data = pd.DataFrame(
            {
                "역량": ["Python", "데이터 표현", "UI 구성", "문제 해결"],
                "현재 관심도": [82, 88, 91, 94],
            }
        )
        st.bar_chart(
            skill_data,
            x="역량",
            y="현재 관심도",
            color="#2d8b83",
            height=260,
        )
    with message_col:
        st.info(
            "**나의 학습 방식**\n\n"
            "예제를 따라 해 본 뒤, 색상·레이아웃·기능을 바꾸면서 원리를 확인합니다. "
            "완성한 결과는 다시 실행해 오류가 없는지 점검합니다."
        )
        st.success("이번 목표: 세 가지 정보를 하나의 인터랙티브 웹페이지로 완성하기")


with schedule_tab:
    st.subheader("나의 주간 수업시간표")
    st.caption("요일별 수업과 공강을 한눈에 확인할 수 있도록 정리했습니다.")

    schedule = pd.DataFrame(
        [
            ["09:00–10:15", "컴퓨팅 탐색", "", "컴퓨팅 탐색", "", ""],
            ["10:30–11:45", "", "대학 글쓰기", "", "대학 글쓰기", ""],
            ["12:00–13:00", "점심 · 휴식", "점심 · 휴식", "점심 · 휴식", "점심 · 휴식", "점심 · 휴식"],
            ["13:00–14:15", "데이터의 이해", "", "데이터의 이해", "", ""],
            ["14:30–15:45", "", "창의적 사고", "", "창의적 사고", ""],
            ["16:00–17:15", "개인 학습", "프로젝트", "개인 학습", "프로젝트", "주간 정리"],
        ],
        columns=["시간", "월", "화", "수", "목", "금"],
    )

    st.dataframe(
        schedule,
        hide_index=True,
        use_container_width=True,
        height=292,
        column_config={"시간": st.column_config.TextColumn("시간", width="medium")},
    )

    metric1, metric2, metric3, metric4 = st.columns(4)
    metric1.metric("이번 주 수업", "8회")
    metric2.metric("집중 학습", "4시간")
    metric3.metric("프로젝트", "2회")
    metric4.metric("금요일 여유", "오후")

    st.markdown(
        """
        <div class="schedule-note">
          <b>시간표 활용 계획</b><br>
          월·수 공강에는 수업 복습을 하고, 화·목 프로젝트 시간에는 Streamlit 앱을 개선합니다.
          금요일에는 한 주의 학습 내용을 정리합니다.
        </div>
        """,
        unsafe_allow_html=True,
    )


with map_tab:
    st.subheader("가보고 싶은 장소 지도")
    st.caption("한국에서 직접 방문해 보고 싶은 다섯 장소와 그 이유를 지도에 표시했습니다.")

    places = pd.DataFrame(
        {
            "장소": ["경복궁", "부산 해운대", "성산일출봉", "경주 불국사", "여수 오동도"],
            "도시": ["서울", "부산", "제주", "경주", "여수"],
            "lat": [37.5796, 35.1587, 33.4584, 35.7900, 34.7443],
            "lon": [126.9770, 129.1604, 126.9424, 129.3320, 127.7660],
            "가고 싶은 이유": [
                "전통 건축과 서울의 역사를 가까이에서 보고 싶어서",
                "바다와 도시가 함께 있는 풍경을 경험하고 싶어서",
                "일출과 제주의 화산 지형을 직접 보고 싶어서",
                "신라 시대 문화유산을 천천히 둘러보고 싶어서",
                "바닷길과 동백나무 숲을 걸어 보고 싶어서",
            ],
        }
    )

    map_col, list_col = st.columns([1.45, 1], gap="large")
    with map_col:
        st.map(
            places,
            latitude="lat",
            longitude="lon",
            size=13000,
            color="#ef6a5b",
            zoom=5,
            height=460,
        )
    with list_col:
        selected_place = st.selectbox("장소 자세히 보기", places["장소"].tolist())
        selected = places.loc[places["장소"] == selected_place].iloc[0]
        st.markdown(f"### {selected['장소']}")
        st.write(f"**도시:** {selected['도시']}")
        st.write(selected["가고 싶은 이유"])
        st.divider()
        st.dataframe(
            places[["장소", "도시"]],
            hide_index=True,
            use_container_width=True,
            height=214,
        )
        st.caption("지도와 목록은 같은 데이터를 사용하므로 장소를 쉽게 비교할 수 있습니다.")

st.divider()
st.caption("Chapter 10 · Streamlit의 텍스트, 데이터프레임, 레이아웃, 차트, 지도, 위젯을 활용한 웹페이지")
