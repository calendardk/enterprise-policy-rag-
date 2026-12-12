"""Giao diện Chat Streamlit cho Enterprise HR & IT Policy RAG Assistant."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from rag_core import (
    DEFAULT_DATA_DIR,
    DEFAULT_VECTORSTORE_DIR,
    RAGPipeline,
    SUPPORTED_EXTENSIONS,
)

load_dotenv()

st.set_page_config(
    page_title="NovaTech HR & IT Policy Assistant",
    page_icon=":material/corporate_fare:",
    layout="wide",
    initial_sidebar_state="expanded",
)

SUGGESTED_QUESTIONS = [
    "Nhân viên chính thức được WFH tối đa mấy ngày/tuần? Thử việc có được WFH không?",
    "Điều kiện nhận thưởng tháng 13 và hạn mức bảo hiểm NovaCare là bao nhiêu?",
    "Thời gian thử việc, lương thử việc và quy định báo trước khi nghỉ việc như thế nào?",
    "Có được dán mã nguồn vào ChatGPT miễn phí không? Mất laptop phải báo trong bao lâu?",
]


@st.cache_resource(show_spinner="Đang nạp kho tài liệu chính sách...")
def get_rag_pipeline() -> RAGPipeline:
    """Khởi tạo và giữ sẵn RAGPipeline trong bộ nhớ để phản hồi nhanh."""
    pipeline = RAGPipeline(
        data_dir=DEFAULT_DATA_DIR,
        vectorstore_dir=DEFAULT_VECTORSTORE_DIR,
    )
    pipeline.ensure_ready()
    return pipeline


def list_data_files(data_dir: Path) -> list[Path]:
    """Liệt kê danh sách file chính sách hợp lệ trong thư mục data/."""
    if not data_dir.exists():
        return []
    return sorted(
        p for p in data_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def render_sources(sources: list[dict]) -> None:
    """Hiển thị danh sách nguồn trích dẫn dưới mỗi câu trả lời của AI."""
    if not sources:
        return
    with st.expander("Nguồn trích dẫn", expanded=False):
        for idx, src in enumerate(sources, start=1):
            st.markdown(
                f"**{idx}. `{src['source']}` — Trang {src['page']}** "
                f"*(RRF: `{src.get('score', 0):.4f}` | Vector: `{src.get('vector_score', 0):.3f}` | BM25: `{src.get('bm25_score', 0):.2f}`)*"
            )
            st.caption(src["text"])
            if idx < len(sources):
                st.divider()


# Khởi tạo session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

pipeline = get_rag_pipeline()

# ========================== SIDEBAR ==========================
with st.sidebar:
    st.title("Cấu hình & tài liệu")

    # Trạng thái API Key (ưu tiên đọc từ .env, hỗ trợ nhập nhanh nếu chưa tạo .env)
    env_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    custom_api_key = ""
    if env_api_key:
        st.success("Đã nạp `GEMINI_API_KEY` từ `.env`")
    else:
        st.warning("Chưa thấy `GEMINI_API_KEY` trong `.env`")
        custom_api_key = st.text_input(
            "Nhập tạm Gemini API Key",
            type="password",
            placeholder="AIza...",
            help="Khuyến nghị lưu lâu dài trong file .env",
        ).strip()

    active_api_key = env_api_key or custom_api_key

    st.divider()

    # Điều chỉnh tham số truy xuất Top-k
    top_k = st.slider(
        "Số đoạn trích xuất (Top-k)",
        min_value=1,
        max_value=10,
        value=4,
        step=1,
        help="Số đoạn tài liệu phù hợp nhất (Hybrid FAISS + BM25 RRF) đưa vào ngữ cảnh cho Gemini.",
    )

    st.divider()

    # Upload tài liệu mới và Rebuild Index
    st.subheader("Kho tài liệu chính sách")
    uploaded_files = st.file_uploader(
        "Tải thêm tài liệu (.pdf, .txt, .md)",
        type=["pdf", "txt", "md"],
        accept_multiple_files=True,
    )

    if st.button(
        "Cập nhật tài liệu (Rebuild Index)",
        icon=":material/refresh:",
        width="stretch",
        type="primary",
    ):
        DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
        saved_names: list[str] = []
        if uploaded_files:
            for up_file in uploaded_files:
                target_path = DEFAULT_DATA_DIR / Path(up_file.name).name
                target_path.write_bytes(up_file.getvalue())
                saved_names.append(target_path.name)

        with st.spinner("Đang chia đoạn và xây dựng lại FAISS + BM25 Index..."):
            try:
                build_info = pipeline.build_index()
                msg = (
                    f"Đã cập nhật thành công: {build_info['num_files']} tài liệu, "
                    f"{build_info['num_chunks']} chunks."
                )
                if saved_names:
                    msg = f"Đã lưu {', '.join(saved_names)}. " + msg
                st.success(msg)
            except Exception as exc:
                st.error(f"Lỗi khi Rebuild Index: {exc}")

    # Hiển thị thống kê & danh sách tài liệu hiện tại
    stats = pipeline.get_stats()
    col_m1, col_m2 = st.columns(2)
    col_m1.metric("Tài liệu", stats["num_files"])
    col_m2.metric("Chunks", stats["num_chunks"])

    with st.expander("Danh sách tài liệu đang nạp", expanded=False):
        for fpath in list_data_files(DEFAULT_DATA_DIR):
            st.markdown(f"- `{fpath.name}`")

    st.divider()

    if st.button(
        "Xóa lịch sử trò chuyện",
        icon=":material/delete:",
        width="stretch",
    ):
        st.session_state.messages = []
        st.session_state.pending_prompt = None
        st.rerun()

    st.caption(
        f"**LLM:** `{pipeline.gemini_model_name}`  \n"
        f"**Embedding:** `paraphrase-multilingual-MiniLM-L12-v2`  \n"
        f"**Retrieval:** Hybrid (FAISS + BM25 RRF)"
    )

# ========================== MAIN CHAT UI ==========================
st.title("Trợ lý Chính sách HR & IT — NovaTech")
st.caption(
    "Hỏi đáp quy định nghỉ phép, lương thưởng, thử việc, bảo mật và hỗ trợ IT dựa trên tài liệu nội bộ."
)

# Hiển thị câu hỏi gợi ý bấm nhanh khi mới bắt đầu cuộc trò chuyện
if not st.session_state.messages:
    st.subheader("Gợi ý câu hỏi nhanh")
    col1, col2 = st.columns(2)
    for idx, question in enumerate(SUGGESTED_QUESTIONS):
        target_col = col1 if idx % 2 == 0 else col2
        if target_col.button(question, key=f"suggest_{idx}", width="stretch"):
            st.session_state.pending_prompt = question
            st.rerun()

# Render lịch sử hội thoại
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("sources"):
            render_sources(message["sources"])

# Nhận câu hỏi từ ô chat hoặc từ nút gợi ý
typed_prompt = st.chat_input(
    "Nhập câu hỏi về chính sách công ty (VD: Phép tồn chuyển được mấy ngày?)...",
    submit_mode="disable",
)
prompt = typed_prompt or st.session_state.pending_prompt
if st.session_state.pending_prompt:
    st.session_state.pending_prompt = None

if prompt:
    history_before_turn = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages
    ]
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if not active_api_key:
            error_msg = (
                "Chưa cấu hình `GEMINI_API_KEY`. Vui lòng thêm key vào file `.env` "
                "hoặc nhập tạm ở thanh bên trái để bắt đầu hỏi đáp."
            )
            st.error(error_msg)
            st.session_state.messages.append(
                {"role": "assistant", "content": error_msg, "sources": []}
            )
        else:
            with st.spinner("Đang tra cứu chính sách và tổng hợp câu trả lời..."):
                try:
                    result = pipeline.ask(
                        query=prompt,
                        top_k=top_k,
                        chat_history=history_before_turn,
                        api_key=active_api_key,
                    )
                    answer = result["answer"]
                    sources = result["sources"]
                    st.markdown(answer)
                    render_sources(sources)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer, "sources": sources}
                    )
                except Exception as exc:
                    err_text = f"Đã xảy ra lỗi khi gọi Gemini API: `{exc}`"
                    st.error(err_text)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": err_text, "sources": []}
                    )
