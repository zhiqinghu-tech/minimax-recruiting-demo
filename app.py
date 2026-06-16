import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="AI招聘运营助手",
    page_icon="📊",
    layout="wide"
)

st.title("AI招聘运营助手")
st.caption("基于 MiniMax AI公司全流程招聘模拟项目的可运行Demo")

DEFAULT_FILE = "MiniMax_AI公司全流程招聘模拟项目.xlsx"


@st.cache_data
def load_excel(file):
    return pd.read_excel(file, sheet_name=None, header=2)


def get_sheet(sheets, name):
    return sheets.get(name, pd.DataFrame())


def make_interview_question(row):
    job = str(row.get("目标岗位", ""))
    note = str(row.get("适配说明", row.get("备注", "")))

    if "算法" in job or "LLM" in job or "NLP" in job:
        return "请候选人说明项目中自己具体负责的模块、模型效果如何评估，以及是否独立完成关键代码。"
    if "Infra" in job or "系统" in job:
        return "请候选人说明一次工程排查经历，例如环境部署、性能问题或Linux/CUDA相关问题如何定位。"
    if "后端" in job:
        return "请候选人介绍一个后端接口或系统项目，重点说明数据库设计、接口联调和异常处理。"
    if "HR" in job or "招聘" in job:
        return "请候选人说明如何理解技术岗关键词，以及如何用Excel/AI工具提升招聘跟进效率。"
    if "产品" in job or "运营" in job:
        return "请候选人举例说明如何整理用户反馈，并把反馈转化为产品或运营动作。"
    return "请候选人补充说明项目细节、岗位意愿、可到岗时间和协作经历。"


def make_invitation(row):
    candidate = row.get("候选人ID", "同学")
    job = row.get("目标岗位", "相关岗位")
    return f"""你好，{candidate}。我们看到你的经历与「{job}」方向有一定匹配度，想进一步了解你的项目经历、可到岗时间和实习意愿。如果你方便的话，可以安排一次线上沟通。"""


def main():
    st.sidebar.header("数据来源")

    uploaded_file = st.sidebar.file_uploader(
        "上传招聘项目Excel",
        type=["xlsx"]
    )

    try:
        if uploaded_file is not None:
            sheets = load_excel(uploaded_file)
            st.sidebar.success("已读取上传的Excel")
        else:
            sheets = load_excel(DEFAULT_FILE)
            st.sidebar.success("已读取默认Excel")
    except Exception as e:
        st.error("没有成功读取Excel。请确认Excel和 app.py 放在同一个文件夹里。")
        st.code(str(e))
        return

    candidates = get_sheet(sheets, "候选人库")
    scoring = get_sheet(sheets, "自动评分")
    follow = get_sheet(sheets, "候选人沟通跟进")
    jd = get_sheet(sheets, "招聘需求确认")
    hr_score = get_sheet(sheets, "HR岗评分")

    st.sidebar.header("功能选择")
    page = st.sidebar.radio(
        "选择页面",
        ["首页看板", "岗位需求", "候选人筛选", "候选人详情", "HR岗匹配"]
    )

    if page == "首页看板":
        st.subheader("招聘漏斗看板")

        if not follow.empty and "阶段级别" in follow.columns:
            total = len(follow)
            touched = (follow["阶段级别"] >= 2).sum()
            replied = (follow["阶段级别"] >= 3).sum()
            passed = (follow["阶段级别"] >= 4).sum()
            interviewed = (follow["阶段级别"] >= 5).sum()
            offer = (follow["阶段级别"] >= 7).sum()
            onboard = (follow["阶段级别"] >= 8).sum()

            cols = st.columns(7)
            cols[0].metric("候选人池", total)
            cols[1].metric("已触达", touched)
            cols[2].metric("已回复", replied)
            cols[3].metric("初筛通过", passed)
            cols[4].metric("进入面试", interviewed)
            cols[5].metric("Offer沟通", offer)
            cols[6].metric("已入职", onboard)

            funnel_df = pd.DataFrame({
                "阶段": ["候选人池", "已触达", "已回复", "初筛通过", "进入面试", "Offer沟通", "已入职"],
                "人数": [total, touched, replied, passed, interviewed, offer, onboard]
            })

            st.bar_chart(funnel_df.set_index("阶段"))

            st.subheader("候选人跟进表")
            st.dataframe(follow, use_container_width=True)
        else:
            st.warning("没有找到候选人沟通跟进数据。")

    elif page == "岗位需求":
        st.subheader("岗位需求确认")

        if not jd.empty:
            st.dataframe(jd, use_container_width=True)
        else:
            st.warning("没有找到招聘需求确认表。")

    elif page == "候选人筛选":
        st.subheader("候选人自动筛选")

        if scoring.empty:
            st.warning("没有找到自动评分表。")
            return

        job_options = ["全部"] + sorted(scoring["目标岗位"].dropna().unique().tolist())
        selected_job = st.selectbox("选择岗位", job_options)

        result = scoring.copy()

        if selected_job != "全部":
            result = result[result["目标岗位"] == selected_job]

        if "总分(100)" in result.columns:
            result = result.sort_values("总分(100)", ascending=False)

        show_cols = [
            "候选人ID", "目标岗位", "总分(100)", "推荐等级",
            "推荐动作", "适配说明", "排名"
        ]
        show_cols = [c for c in show_cols if c in result.columns]

        st.dataframe(result[show_cols], use_container_width=True)

        st.subheader("Top候选人推荐")
        top_n = st.slider("展示前几名", 3, 15, 10)
        st.dataframe(result[show_cols].head(top_n), use_container_width=True)

    elif page == "候选人详情":
        st.subheader("候选人详情与面试追问")

        if scoring.empty:
            st.warning("没有找到自动评分表。")
            return

        candidate_ids = scoring["候选人ID"].dropna().unique().tolist()
        selected_id = st.selectbox("选择候选人", candidate_ids)

        row = scoring[scoring["候选人ID"] == selected_id].iloc[0]

        col1, col2, col3 = st.columns(3)
        col1.metric("候选人", row.get("候选人ID", ""))
        col2.metric("总分", row.get("总分(100)", ""))
        col3.metric("推荐等级", row.get("推荐等级", ""))

        st.markdown("### 推荐理由")
        st.write(row.get("适配说明", "暂无"))

        st.markdown("### 推荐动作")
        st.write(row.get("推荐动作", "暂无"))

        st.markdown("### 面试追问")
        st.info(make_interview_question(row))

        st.markdown("### 候选人邀约话术")
        st.text_area("可复制话术", make_invitation(row), height=120)

    elif page == "HR岗匹配":
        st.subheader("HR实习岗匹配分析")

        if hr_score.empty:
            st.warning("没有找到HR岗评分表。")
            return

        if "HR岗总分(100)" in hr_score.columns:
            hr_score = hr_score.sort_values("HR岗总分(100)", ascending=False)

        show_cols = [
            "候选人ID", "目标岗位", "HR岗总分(100)", "推荐等级",
            "推荐理由", "排名"
        ]
        show_cols = [c for c in show_cols if c in hr_score.columns]

        st.dataframe(hr_score[show_cols], use_container_width=True)


if __name__ == "__main__":
    main()
