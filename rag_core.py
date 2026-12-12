"""Module lõi cho hệ thống Enterprise HR & IT Policy RAG Assistant.

Dùng chung cho cả `rag_pipeline.ipynb` và giao diện `app.py`:
- Đọc tài liệu .pdf, .md, .txt kèm metadata (source, page)
- Chia đoạn bằng RecursiveCharacterTextSplitter
- Tạo & lưu/tải Vector Store (FAISS + SentenceTransformers đa ngôn ngữ)
- Hybrid Retrieval (FAISS Vector Search + BM25 Keyword Search với RRF)
- Sinh câu trả lời chống bịa đặt bằng Gemini API (`google-genai`, `gemini-3.5-flash-lite`)
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import faiss
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from rank_bm25 import BM25Okapi

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

# Nạp biến môi trường từ file .env (nếu có)
load_dotenv()

DEFAULT_DATA_DIR = Path("data")
DEFAULT_VECTORSTORE_DIR = Path("vectorstore")
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
SUPPORTED_EXTENSIONS = {".pdf", ".md", ".txt"}

SYSTEM_PROMPT = """Bạn là Trợ lý Chính sách Nhân sự (HR) & Công nghệ Thông tin (IT) nội bộ của Công ty Cổ phần Công nghệ NovaTech Việt Nam.

QUY TẮC BẮT BUỘC:
1. CHỈ trả lời dựa trên các đoạn tài liệu được cung cấp trong phần [NGỮ CẢNH TÀI LIỆU].
2. TUYỆT ĐỐI KHÔNG tự bịa đặt, không suy diễn thêm và không sử dụng kiến thức bên ngoài tài liệu.
3. Nếu ngữ cảnh không chứa thông tin để trả lời câu hỏi, hãy trả lời rõ ràng:
   "Xin lỗi, tôi không tìm thấy thông tin này trong tài liệu chính sách hiện có của công ty. Bạn vui lòng liên hệ Phòng Nhân sự (HR) hoặc IT Helpdesk (#it-helpdesk) để được hỗ trợ chính xác hơn."
4. Trả lời bằng tiếng Việt rõ ràng, mạch lạc, có gạch đầu dòng khi cần. Nêu đầy đủ con số, mốc thời gian, điều kiện và ngoại lệ nếu có trong tài liệu.
5. Luôn trích dẫn nguồn ngay trong câu trả lời theo định dạng `[Tên file - Trang X]`."""


@dataclass
class DocumentChunk:
    """Biểu diễn một đoạn văn bản kèm metadata nguồn gốc."""

    chunk_id: int
    text: str
    source: str
    page: int


def tokenize_vietnamese(text: str) -> list[str]:
    """Tách từ đơn giản hỗ trợ Unicode tiếng Việt cho BM25."""
    return re.findall(r"\w+", text.lower())


def load_documents(data_dir: str | Path = DEFAULT_DATA_DIR) -> list[dict[str, Any]]:
    """Đọc toàn bộ file .pdf, .md, .txt trong thư mục data_dir kèm metadata (source, page)."""
    data_path = Path(data_dir)
    if not data_path.exists():
        raise FileNotFoundError(f"Không tìm thấy thư mục tài liệu: {data_path}")

    documents: list[dict[str, Any]] = []
    files = sorted(
        p for p in data_path.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    for file_path in files:
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            reader = PdfReader(str(file_path))
            for page_idx, page in enumerate(reader.pages, start=1):
                content = (page.extract_text() or "").strip()
                if content:
                    documents.append(
                        {
                            "text": content,
                            "source": file_path.name,
                            "page": page_idx,
                        }
                    )
        else:
            content = file_path.read_text(encoding="utf-8", errors="ignore").strip()
            if content:
                documents.append(
                    {
                        "text": content,
                        "source": file_path.name,
                        "page": 1,
                    }
                )

    return documents


def split_documents(
    documents: list[dict[str, Any]],
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[DocumentChunk]:
    """Chia nhỏ tài liệu thành các chunks bằng RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )

    chunks: list[DocumentChunk] = []
    chunk_id = 0
    for doc in documents:
        parts = splitter.split_text(doc["text"])
        for part in parts:
            cleaned = part.strip()
            if cleaned:
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        text=cleaned,
                        source=doc["source"],
                        page=int(doc["page"]),
                    )
                )
                chunk_id += 1

    return chunks


class RAGPipeline:
    """Pipeline RAG dùng chung: FAISS Vector Search + BM25 (RRF) + Gemini API."""

    def __init__(
        self,
        data_dir: str | Path = DEFAULT_DATA_DIR,
        vectorstore_dir: str | Path = DEFAULT_VECTORSTORE_DIR,
        embedding_model_name: str = DEFAULT_EMBEDDING_MODEL,
        gemini_model_name: str = DEFAULT_GEMINI_MODEL,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.vectorstore_dir = Path(vectorstore_dir)
        self.embedding_model_name = embedding_model_name
        self.gemini_model_name = gemini_model_name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self._embedder: SentenceTransformer | None = None
        self.index: faiss.Index | None = None
        self.chunks: list[DocumentChunk] = []
        self.bm25: BM25Okapi | None = None

    @property
    def embedder(self) -> SentenceTransformer:
        """Lazy-load mô hình embedding đa ngôn ngữ chạy local khi thực sự cần mã hóa."""
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer

            self._embedder = SentenceTransformer(self.embedding_model_name)
        return self._embedder

    @property
    def index_file(self) -> Path:
        return self.vectorstore_dir / "index.faiss"

    @property
    def chunks_file(self) -> Path:
        return self.vectorstore_dir / "chunks.json"

    def _encode_texts(self, texts: list[str]) -> np.ndarray:
        """Tạo vector embedding đã chuẩn hóa L2 (để tính Cosine Similarity bằng Inner Product)."""
        embeddings = self.embedder.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(embeddings, dtype=np.float32)

    def _build_bm25(self) -> None:
        tokenized_corpus = [tokenize_vietnamese(c.text) for c in self.chunks]
        self.bm25 = BM25Okapi(tokenized_corpus) if tokenized_corpus else None

    def build_index(self) -> dict[str, int]:
        """Đọc tài liệu, chia chunk, tạo FAISS + BM25 index và lưu xuống `vectorstore/`."""
        documents = load_documents(self.data_dir)
        if not documents:
            raise ValueError(
                f"Không tìm thấy tài liệu hợp lệ (.pdf, .md, .txt) trong '{self.data_dir}'."
            )

        self.chunks = split_documents(
            documents,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )

        # Tạo vector embeddings & FAISS IndexFlatIP (Cosine Similarity trên vector chuẩn hóa)
        embeddings = self._encode_texts([c.text for c in self.chunks])
        dim = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(embeddings)

        # Xây dựng BM25 index
        self._build_bm25()

        # Lưu index xuống đĩa bằng serialize_index để an toàn với đường dẫn Unicode trên Windows
        self.vectorstore_dir.mkdir(parents=True, exist_ok=True)
        serialized = faiss.serialize_index(self.index)
        self.index_file.write_bytes(serialized.tobytes())

        payload = {
            "embedding_model": self.embedding_model_name,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "chunks": [asdict(c) for c in self.chunks],
        }
        self.chunks_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        unique_sources = {c.source for c in self.chunks}
        return {"num_files": len(unique_sources), "num_chunks": len(self.chunks)}

    def load_index(self) -> bool:
        """Tải FAISS index và danh sách chunks từ `vectorstore/`. Trả về False nếu chưa có."""
        if not self.index_file.exists() or not self.chunks_file.exists():
            return False

        raw_bytes = self.index_file.read_bytes()
        raw_arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        self.index = faiss.deserialize_index(raw_arr)

        payload = json.loads(self.chunks_file.read_text(encoding="utf-8"))
        self.chunks = [DocumentChunk(**item) for item in payload.get("chunks", [])]
        self._build_bm25()
        return len(self.chunks) > 0

    def ensure_ready(self) -> None:
        """Tải index sẵn có hoặc tự động build mới nếu chưa tồn tại."""
        if self.index is not None and self.chunks:
            return
        if not self.load_index():
            self.build_index()

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        rrf_k: int = 60,
        mode: str = "hybrid",
    ) -> list[dict[str, Any]]:
        """Truy xuất Top-k chunks theo chế độ 'hybrid' (FAISS + BM25 + RRF), 'vector', hoặc 'bm25'."""
        self.ensure_ready()
        assert self.index is not None

        n_chunks = len(self.chunks)
        if n_chunks == 0:
            return []

        top_k = max(1, min(top_k, n_chunks))
        candidate_k = min(max(top_k * 3, 15), n_chunks)

        # 1. Vector Search (FAISS)
        query_vec = self._encode_texts([query])
        vec_scores, vec_indices = self.index.search(query_vec, candidate_k)
        vector_rank_map: dict[int, int] = {}
        vector_score_map: dict[int, float] = {}
        for rank, (idx, score) in enumerate(
            zip(vec_indices[0].tolist(), vec_scores[0].tolist()), start=1
        ):
            if idx >= 0:
                vector_rank_map[idx] = rank
                vector_score_map[idx] = float(score)

        # 2. Keyword Search (BM25)
        bm25_rank_map: dict[int, int] = {}
        bm25_score_map: dict[int, float] = {}
        if self.bm25 is not None:
            query_tokens = tokenize_vietnamese(query)
            if query_tokens:
                raw_bm25 = self.bm25.get_scores(query_tokens)
                ranked_bm25 = np.argsort(raw_bm25)[::-1][:candidate_k]
                rank = 1
                for idx in ranked_bm25.tolist():
                    score = float(raw_bm25[idx])
                    if score > 0:
                        bm25_rank_map[idx] = rank
                        bm25_score_map[idx] = score
                        rank += 1

        # 3. Tổng hợp điểm theo chế độ truy xuất
        if mode == "vector":
            ordered_ids = sorted(
                vector_rank_map.keys(), key=lambda i: vector_rank_map[i]
            )[:top_k]
            score_fn = lambda i: vector_score_map.get(i, 0.0)
        elif mode == "bm25":
            ordered_ids = sorted(
                bm25_rank_map.keys(), key=lambda i: bm25_rank_map[i]
            )[:top_k]
            score_fn = lambda i: bm25_score_map.get(i, 0.0)
        else:
            # Reciprocal Rank Fusion (RRF): score(d) = sum(1 / (rrf_k + rank))
            candidate_ids = set(vector_rank_map.keys()) | set(bm25_rank_map.keys())
            rrf_scores: dict[int, float] = {}
            for idx in candidate_ids:
                score = 0.0
                if idx in vector_rank_map:
                    score += 1.0 / (rrf_k + vector_rank_map[idx])
                if idx in bm25_rank_map:
                    score += 1.0 / (rrf_k + bm25_rank_map[idx])
                rrf_scores[idx] = score

            ordered_ids = sorted(
                rrf_scores.keys(),
                key=lambda i: (rrf_scores[i], vector_score_map.get(i, 0.0)),
                reverse=True,
            )[:top_k]
            score_fn = lambda i: rrf_scores[i]

        results: list[dict[str, Any]] = []
        for idx in ordered_ids:
            chunk = self.chunks[idx]
            results.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "source": chunk.source,
                    "page": chunk.page,
                    "score": round(float(score_fn(idx)), 5),
                    "vector_score": round(vector_score_map.get(idx, 0.0), 4),
                    "bm25_score": round(bm25_score_map.get(idx, 0.0), 4),
                }
            )
        return results

    @staticmethod
    def format_context(retrieved_chunks: list[dict[str, Any]]) -> str:
        """Định dạng danh sách đoạn văn truy xuất thành block Context cho LLM."""
        blocks = []
        for i, item in enumerate(retrieved_chunks, start=1):
            header = f"[{i}] Nguồn: {item['source']} (Trang {item['page']})"
            blocks.append(f"{header}\n{item['text']}")
        return "\n\n---\n\n".join(blocks)

    def generate_answer(
        self,
        query: str,
        retrieved_chunks: list[dict[str, Any]],
        chat_history: list[dict[str, str]] | None = None,
        api_key: str | None = None,
    ) -> str:
        """Gọi Gemini API (`google-genai`) để sinh câu trả lời bám sát ngữ cảnh."""
        load_dotenv(override=False)
        key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
        if not key:
            raise EnvironmentError(
                "Chưa cấu hình GEMINI_API_KEY. Vui lòng tạo file `.env` từ `.env.example` và điền API key."
            )

        context_str = self.format_context(retrieved_chunks)
        history_block = ""
        if chat_history:
            recent = chat_history[-4:]
            lines = []
            for msg in recent:
                role = "Người dùng" if msg.get("role") == "user" else "Trợ lý"
                lines.append(f"- {role}: {msg.get('content', '')[:300]}")
            history_block = (
                "[LỊCH SỬ HỘI THOẠI GẦN ĐÂY — chỉ để hiểu ngữ cảnh câu hỏi, không dùng làm nguồn sự thật]\n"
                + "\n".join(lines)
                + "\n\n"
            )

        user_prompt = (
            f"{history_block}"
            f"[NGỮ CẢNH TÀI LIỆU]\n{context_str}\n\n"
            f"[CÂU HỎI CỦA NHÂN VIÊN]\n{query}\n\n"
            "Hãy trả lời chính xác dựa hoàn toàn trên [NGỮ CẢNH TÀI LIỆU] ở trên."
        )

        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model=self.gemini_model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
            ),
        )
        return (response.text or "").strip()

    def ask(
        self,
        query: str,
        top_k: int = 4,
        chat_history: list[dict[str, str]] | None = None,
        api_key: str | None = None,
    ) -> dict[str, Any]:
        """Chạy trọn vẹn chu trình RAG: Truy xuất Hybrid (RRF) -> Sinh câu trả lời Gemini."""
        sources = self.retrieve(query=query, top_k=top_k, mode="hybrid")
        answer = self.generate_answer(
            query=query,
            retrieved_chunks=sources,
            chat_history=chat_history,
            api_key=api_key,
        )
        return {
            "question": query,
            "answer": answer,
            "sources": sources,
            "model": self.gemini_model_name,
        }

    def get_stats(self) -> dict[str, Any]:
        """Trả về thống kê nhanh về kho tài liệu đang nạp."""
        self.ensure_ready()
        sources = sorted({c.source for c in self.chunks})
        return {
            "num_files": len(sources),
            "files": sources,
            "num_chunks": len(self.chunks),
            "embedding_model": self.embedding_model_name,
            "gemini_model": self.gemini_model_name,
        }
