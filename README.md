# Enterprise HR & IT Policy RAG Assistant

Hệ thống hỏi đáp tài liệu chính sách Nhân sự (HR) và Công nghệ Thông tin (IT) nội bộ xây dựng theo kiến trúc Retrieval-Augmented Generation (RAG). Dự án sử dụng mô hình embedding đa ngôn ngữ chạy local, tìm kiếm kết hợp FAISS + BM25 (Reciprocal Rank Fusion), gọi Gemini API (`gemini-3.5-flash-lite`) qua SDK `google-genai` và cung cấp giao diện chat bằng Streamlit.

## Kiến trúc & tính năng chính

- **Đọc đa định dạng tài liệu:** Hỗ trợ `.pdf` (`pypdf`), `.md`, `.txt` và giữ nguyên metadata (`source`, `page`).
- **Chia đoạn văn bản (Chunking):** Sử dụng `RecursiveCharacterTextSplitter` với `chunk_size=500`, `chunk_overlap=100`.
- **Embedding chạy local:** Dùng `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` hỗ trợ tốt tiếng Việt, lưu và tải vector index bằng `FAISS` tại thư mục `vectorstore/`.
- **Hybrid Retrieval (RRF):** Kết hợp tìm kiếm ngữ nghĩa (`FAISS`) và tìm kiếm từ khóa (`rank_bm25`) thông qua Reciprocal Rank Fusion để chọn Top-k đoạn văn bản phù hợp nhất.
- **Sinh câu trả lời kiểm soát ảo giác:** Gọi `gemini-3.5-flash-lite` bằng SDK `google-genai` với system prompt ràng buộc chỉ trả lời theo ngữ cảnh truy xuất được và từ chối rõ ràng khi tài liệu không có thông tin.
- **Giao diện web Streamlit:** Hỗ trợ hội thoại nhiều lượt, câu hỏi gợi ý, upload thêm tài liệu `.pdf`/`.txt`/`.md`, cập nhật lại index (Rebuild Index), chỉnh `Top-k` và xem chi tiết nguồn trích dẫn dưới mỗi câu trả lời.
- **Notebook đánh giá:** Thống kê phân bố chunk, đo `Retrieval Hit Rate@k` (Vector, BM25, Hybrid RRF) và kiểm tra khả năng từ chối câu hỏi ngoài phạm vi tài liệu trên 12 câu kiểm thử.

## Cấu trúc thư mục

```text
.
├── data/                                        # Tài liệu chính sách nội bộ (.md, .pdf, .txt)
│   ├── 01_chinh_sach_nghi_phep_va_lam_viec.md
│   ├── 02_luong_thuong_va_phuc_loi.md
│   ├── 03_onboarding_va_danh_gia.md
│   └── 04_chinh_sach_bao_mat_va_it.md
├── Images/                                      # Biểu đồ thống kê & đánh giá xuất từ notebook
│   ├── chunk_statistics.png
│   └── evaluation_results.png
├── vectorstore/                                 # FAISS index và chunks.json (tự động tạo khi chạy)
├── rag_core.py                                  # Module RAG dùng chung cho notebook và Streamlit
├── rag_pipeline.ipynb                           # Notebook phân tích, build index và đánh giá hệ thống
├── app.py                                       # Ứng dụng chat Streamlit
├── requirements.txt                             # Danh sách thư viện Python
├── .env.example                                 # Mẫu khai báo biến môi trường
├── .gitignore
└── README.md
```

## Kết quả đánh giá

Thử nghiệm trên 4 tài liệu chính sách nội bộ (tổng cộng **114 chunks**, độ dài trung bình **250 ký tự**) và bộ **12 câu hỏi kiểm thử** (9 câu có đáp án trong tài liệu + 3 câu ngoài phạm vi tài liệu):

| Hạng mục đánh giá | Kết quả |
| :--- | :---: |
| Hybrid Retrieval Hit@1 (9 câu trong tài liệu) | 88.9% |
| Hybrid Retrieval Hit@3 (9 câu trong tài liệu) | 100.0% |
| Hybrid Retrieval Hit@5 (9 câu trong tài liệu) | 100.0% |
| Tỷ lệ từ chối câu hỏi ngoài tài liệu (3 câu OOD, Gemini) | 100.0% |

![Thống kê số lượng và độ dài chunk](Images/chunk_statistics.png)

![Kết quả đánh giá Retrieval Hit Rate và chống bịa đặt](Images/evaluation_results.png)

## Yêu cầu môi trường

- Python 3.10 trở lên
- Gemini API key (có gói miễn phí trên Google AI Studio)

## Cài đặt

### 1. Tạo môi trường ảo và cài thư viện

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Lưu ý: ở lần chạy đầu tiên, `sentence-transformers` sẽ tải mô hình `paraphrase-multilingual-MiniLM-L12-v2` (~470 MB) về cache local.

### 2. Cấu hình Gemini API key

1. Lấy API key tại [Google AI Studio](https://aistudio.google.com/apikey).
2. Tạo file `.env` từ file mẫu:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

3. Mở `.env` và điền API key của bạn:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

## Sử dụng

### Chạy ứng dụng chat Streamlit

```bash
streamlit run app.py
```

Ứng dụng chạy mặc định tại `http://localhost:8501`. Nếu chưa có thư mục `vectorstore/`, hệ thống tự động build index từ dữ liệu trong `data/`. Để bổ sung tài liệu mới, tải file ở thanh bên trái và nhấn **Cập nhật tài liệu (Rebuild Index)**.

### Chạy notebook phân tích và đánh giá

Mở `rag_pipeline.ipynb` bằng VS Code hoặc Jupyter:

```bash
jupyter notebook rag_pipeline.ipynb
```

Chạy lần lượt các cell để kiểm tra phân bố chunk, build index và đánh giá lại trên bộ 12 câu hỏi kiểm thử.
