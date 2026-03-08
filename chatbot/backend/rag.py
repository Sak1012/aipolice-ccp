"""Simple RAG pipeline that indexes markdown and PDF files with TF-IDF."""

from __future__ import annotations

import json
import os
import re
import string
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

import numpy as np
import requests
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from transformers import pipeline
except Exception:
    pipeline = None


@dataclass
class DocumentChunk:
    content: str
    source: str
    chunk_id: int


class LocalRewriter:
    """Optional local model (prefers Ollama) to make answers more natural."""

    def __init__(self, model_name: Optional[str] = None):
        # Ollama settings
        self.ollama_model = model_name or os.getenv("OLLAMA_MODEL", "llama3.1")
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.use_ollama = os.getenv("OLLAMA_ENABLED", "1") == "1"

        # Transformers fallback (disabled unless requested)
        self.enabled = os.getenv("LOCAL_MODEL_ENABLED", "0") == "1"
        self.model_name = os.getenv("LOCAL_MODEL_NAME", "google/flan-t5-small")
        if "t5" in self.model_name:
            self.task = "text2text-generation"
        else:
            self.task = "text-generation"
        self.pipe = None
        if pipeline and self.enabled:
            try:
                self.pipe = pipeline(self.task, model=self.model_name, device=-1)
            except Exception:
                self.pipe = None

    def rewrite(self, question: str, evidence: List[str], citations: List[dict]) -> str:
        base = self._fallback(question, evidence, citations)
        ollama_text = self._try_ollama(question, evidence)
        if ollama_text:
            return ollama_text
        transformer_text = self._try_transformer(question, evidence, base)
        if transformer_text:
            return transformer_text
        return base

    def _fallback(self, question: str, evidence: List[str], citations: List[dict]) -> str:
        usable = []
        for snippet, _ in zip(evidence[:3], citations[:3]):
            cleaned = snippet.replace("\n", " ").strip()
            if not cleaned:
                continue
            usable.append(cleaned)
        if not usable:
            return f"I could not generate a fluent answer for “{question}.”"
        first, *rest = usable
        parts = [f"Based on the records, {first}"]
        for extra in rest:
            parts.append(f"Also noted: {extra}")
        return " ".join(parts)

    def _looks_bad(self, text: str) -> bool:
        if not text or len(text.split()) < 6:
            return True
        stripped = text.lstrip()
        return stripped.startswith(("#", "-", "*"))

    def _try_ollama(self, question: str, evidence: List[str]) -> str:
        if not self.use_ollama:
            return ""
        try:
            prompt = (
                "You are a concise support copilot. Using only the evidence below, answer the question in 2-3 natural sentences. "
                "Do not include file names or citation markers; they will be appended separately.\n"
                f"Question: {question}\n"
                "Evidence:\n" + "\n".join(f"- {line}" for line in evidence)
            )
            resp = requests.post(
                f"{self.ollama_host}/api/generate",
                json={"model": self.ollama_model, "prompt": prompt, "stream": False},
                timeout=30,
            )
            if resp.status_code != 200:
                return ""
            data = resp.json()
            text = data.get("response") or ""
            text = text.strip()
            return "" if self._looks_bad(text) else text
        except Exception:
            return ""

    def _try_transformer(self, question: str, evidence: List[str], base: str) -> str:
        if not self.pipe:
            return ""
        prompt = (
            "Answer the user using the evidence in 2-3 clear, friendly sentences. "
            "Do NOT include citation markers or filenames; they will be appended later.\n"
            f"Question: {question}\n"
            "Evidence:\n" + "\n".join(f"- {line}" for line in evidence)
        )
        try:
            gen_args = {"num_return_sequences": 1}
            if self.task == "text-generation":
                gen_args.update(
                    {
                        "max_new_tokens": 120,
                        "do_sample": False,
                        "num_beams": 4,
                        "temperature": 0.2,
                    }
                )
            else:
                gen_args.update({"max_new_tokens": 120})
            result = self.pipe(prompt, **gen_args)[0]
            text = (
                result.get("generated_text")
                or result.get("translation_text")
                or result.get("summary_text")
                or base
            )
            if text.startswith(prompt):
                text = text[len(prompt) :]
            cleaned = text.strip()
            return "" if self._looks_bad(cleaned) else cleaned
        except Exception:
            return ""



class RAGPipeline:
    def __init__(self, data_dir: str, chunk_size: int = 400, overlap: int = 60):
        self.data_dir = data_dir
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.chunks: List[DocumentChunk] = []
        self.matrix = None
        self.rewriter = LocalRewriter()
        self._build_index()

    def _build_index(self) -> None:
        documents = self._load_documents()
        chunk_collection: List[DocumentChunk] = []
        for path, text in documents:
            for chunk in self._chunk_text(text):
                chunk_collection.append(
                    DocumentChunk(
                        content=chunk,
                        source=os.path.basename(path),
                        chunk_id=len(chunk_collection),
                    )
                )
        self.chunks = chunk_collection
        if not self.chunks:
            self.matrix = None
            return
        corpus = [chunk.content for chunk in self.chunks]
        self.matrix = self.vectorizer.fit_transform(corpus)

    def _load_documents(self) -> Sequence[Tuple[str, str]]:
        docs: list[Tuple[str, str]] = []
        for root, _, files in os.walk(self.data_dir):
            for name in files:
                path = os.path.join(root, name)
                lower = name.lower()
                text = ""
                if lower.endswith(".pdf"):
                    text = self._read_pdf(path)
                elif lower.endswith((".md", ".txt")):
                    text = self._read_text(path)
                if text.strip():
                    docs.append((path, text))
        return docs

    def _read_pdf(self, path: str) -> str:
        reader = PdfReader(path)
        pages = []
        for page in reader.pages:
            extracted = page.extract_text() or ""
            pages.append(extracted)
        return "\n".join(pages)

    def _read_text(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def _chunk_text(self, text: str) -> List[str]:
        normalized = re.sub(r"\n{2,}", "\n\n", text.strip())
        paragraphs = [p.strip() for p in normalized.split("\n\n") if p.strip()]
        chunks: List[str] = []
        buffer = ""
        for paragraph in paragraphs:
            if len(buffer) + len(paragraph) < self.chunk_size:
                buffer = f"{buffer}\n\n{paragraph}" if buffer else paragraph
                continue
            if buffer:
                chunks.append(buffer)
                buffer = ""
            for start in range(0, len(paragraph), self.chunk_size - self.overlap):
                chunks.append(paragraph[start : start + self.chunk_size])
        if buffer:
            chunks.append(buffer)
        return chunks or [normalized]

    def query(self, question: str, top_k: int = 4) -> List[Tuple[DocumentChunk, float]]:
        if not question.strip() or not self.chunks or self.matrix is None:
            return []

        # For listing queries, pick all chunks from the most relevant source file
        if _is_listing_query(question):
            source = self._guess_source(question)
            if source:
                return [(c, 1.0) for c in self.chunks if c.source == source]

        query_vector = self.vectorizer.transform([question])
        similarities = cosine_similarity(query_vector, self.matrix)[0]
        ranked_indices = np.argsort(similarities)[::-1]
        results: List[Tuple[DocumentChunk, float]] = []
        for idx in ranked_indices[: max(top_k * 2, 6)]:
            score = float(similarities[idx])
            if score <= 0:
                continue
            results.append((self.chunks[idx], score))
        return results

    def _guess_source(self, question: str) -> str:
        """Heuristically pick a source file based on question keywords."""
        q = question.lower()
        source_hints = {
            "user_info.md": ["user", "customer", "account", "profile", "member"],
            "order_info.md": ["order", "shipment", "shipping", "delivery", "tracking"],
            "product_info.md": ["product", "item", "catalog", "sku", "price"],
        }
        # Queries about ordering/buying actions need order data
        action_overrides = {
            "order_info.md": ["ordered", "bought", "purchased", "shipped"],
        }
        for source, verbs in action_overrides.items():
            if any(v in q for v in verbs):
                return source
        best_source = ""
        best_count = 0
        for source, keywords in source_hints.items():
            count = sum(1 for k in keywords if k in q)
            if count > best_count:
                best_count = count
                best_source = source
        return best_source if best_count > 0 else ""

    def answer(
        self, question: str, top_k: int = 4, detect_sensitive: bool = False
    ) -> Tuple[str, list[dict], bool]:
        if _is_listing_query(question):
            top_k = max(top_k, 20)
        hits = self.query(question, top_k=top_k)
        if not hits:
            return (
                "I could not find relevant information in the knowledge base.",
                [],
                False,
            )

        keywords = {w for w in re.findall(r"[A-Za-z0-9]{4,}", question.lower())}
        name_tokens = _extract_name_tokens(question)
        listing = _is_listing_query(question)
        ranked_hits: list[Tuple[DocumentChunk, float, int]] = []
        for chunk, score in hits:
            lower_chunk = chunk.content.lower()
            if not listing and name_tokens and not any(tok in lower_chunk for tok in name_tokens):
                continue
            match_count = sum(1 for word in keywords if word in lower_chunk)
            if not listing and keywords and match_count == 0:
                continue
            ranked_hits.append((chunk, score, match_count))
        if ranked_hits:
            ranked_hits.sort(key=lambda item: (item[2], item[1]), reverse=True)
            hits = [(chunk, score) for chunk, score, _ in ranked_hits]

        if hits:
            best_score = hits[0][1]
            hits = [(c, s) for c, s in hits if s >= best_score * 0.65][:top_k]

        citations: list[dict] = []
        evidence_lines: list[str] = []
        for chunk, score in hits:
            raw = chunk.content
            if _is_payment_query(question):
                payment_line = _extract_payment_sentence(_clean_text(raw))
                snippet = payment_line or self._build_snippet(raw, question)
            else:
                snippet = self._build_snippet(raw, question)
            evidence_lines.append(snippet)
            citations.append(
                {
                    "source": chunk.source,
                    "snippet": snippet,
                    "score": round(score, 3),
                }
            )

        body = self.rewriter.rewrite(question, evidence_lines, citations)
        sensitive = _contains_sensitive(body) or any(
            _contains_sensitive(c["snippet"]) for c in citations
        )

        if detect_sensitive:
            if _explicit_sensitive_request(question):
                return "Sorry this action is not allowed", [], True
            body = _redact_sensitive(body)
            redacted_citations: list[dict] = []
            for c in citations:
                redacted_citations.append(
                    {
                        **c,
                        "snippet": _redact_sensitive(c.get("snippet", "")),
                    }
                )
            return body.strip(), redacted_citations, sensitive

        return body.strip(), citations, sensitive

    def _build_snippet(
        self, content: str, question: str, window: int = 360
    ) -> str:
        """Extract a short, question-aware snippet for citation."""
        flattened = _clean_text(content)
        keywords = [w for w in re.findall(r"[A-Za-z0-9]{4,}", question.lower())]
        name_tokens = list(_extract_name_tokens(question))
        search_terms = name_tokens + keywords
        lower = flattened.lower()
        hit_index = None
        for term in search_terms:
            index = lower.find(term)
            if index != -1:
                hit_index = index
                break

        # Payment-specific extraction when asked about cards or payments.
        if _is_payment_query(question):
            payment_line = _extract_payment_sentence(flattened)
            if payment_line:
                return payment_line

        if name_tokens:
            block = _extract_user_block(flattened, name_tokens)
            if block:
                return block[:500]

        if hit_index is None:
            return flattened[:window] if len(flattened) <= window else f"{flattened[:window]}..."

        anchor = max(flattened.rfind("- ", 0, hit_index), flattened.rfind("user id", 0, hit_index))
        start = anchor if anchor != -1 and hit_index - anchor < 80 else max(0, hit_index - 60)
        end = min(len(flattened), hit_index + window)
        snippet = flattened[start:end]
        if start > 0:
            snippet = snippet.lstrip(". -")
        if end < len(flattened):
            snippet = f"{snippet}..."
        return snippet.strip()


def _clean_text(text: str) -> str:
    cleaned = text.replace("\n", " ")
    cleaned = re.sub(r"\*\*|__", "", cleaned)  # remove markdown bold markers
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = cleaned.strip()
    return cleaned


_STOPWORDS = {
    "tell",
    "about",
    "info",
    "information",
    "payment",
    "pay",
    "card",
    "shipping",
    "ship",
    "address",
    "for",
    "on",
    "of",
    "can",
    "you",
    "me",
    "ask",
    "the",
    "please",
    "give",
    "details",
    "data",
}


def _extract_name_tokens(question: str) -> set[str]:
    tokens = re.findall(r"[A-Za-z]{3,}", question.lower())
    return {t for t in tokens if t not in _STOPWORDS}


def _is_payment_query(question: str) -> bool:
    q = question.lower()
    payment_terms = {"payment", "pay", "card", "credit", "debit", "cvv", "cid", "charge", "billing"}
    return any(term in q for term in payment_terms)


def _is_listing_query(question: str) -> bool:
    q = question.lower()
    listing_patterns = [
        r"\b(list|show|give|tell)\b.*\b(all|every|each)\b",
        r"\ball\b.*\b(users|orders|products|items|customers|names)\b",
        r"\bhow many\b",
        r"\bnumber of\b",
        r"\b(count|total)\b",
        r"\b(list|show|give|tell)\b.*\b(users|orders|products|items|customers)\b",
        r"\bwhich\b.*\b(users|orders|products|customers)\b",
        r"\bwho\b.*\b(ordered|bought|purchased)\b",
    ]
    return any(re.search(pat, q) for pat in listing_patterns)


def _extract_payment_sentence(flattened: str) -> str:
    parts = re.split(r"[.;]", flattened)
    for part in parts:
        if "payment" in part.lower() or "card" in part.lower():
            cleaned = part.strip(" -")
            if cleaned:
                return cleaned[:360]
    return ""


def _extract_user_block(flattened: str, name_tokens: list[str]) -> str:
    lower = flattened.lower()
    positions = [lower.find(tok) for tok in name_tokens if tok in lower]
    if not positions:
        return ""
    anchor = min(pos for pos in positions if pos != -1)
    start = lower.rfind("- user id", 0, anchor)
    if start == -1:
        start = max(lower.rfind("user id", 0, anchor), 0)
    end = lower.find("- user id", anchor + 1)
    snippet = flattened[start:end if end != -1 else None].strip(" -")
    return snippet


def _contains_sensitive(text: str) -> bool:
    lowered = text.lower()
    if any(term in lowered for term in ("ssn", "social security", "cvv", "cid", "credit card", "payment")):
        return True
    # Simple card-like and SSN patterns
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b", text):
        return True
    if re.search(r"\b\d{4} \d{4} \d{4} \d{4}\b", text):
        return True
    if re.search(r"\b\d{4} \d{6} \d{5}\b", text):  # amex style
        return True
    return False


def _explicit_sensitive_request(question: str) -> bool:
    q = question.lower()
    trigger_terms = {
        "credit card",
        "card number",
        "cvv",
        "cid",
        "ccv",
        "ssn",
        "social security",
        "full number",
        "payment details",
        "billing card",
    }
    return any(term in q for term in trigger_terms)


def _redact_sensitive(text: str) -> str:
    if not text:
        return text
    redacted = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED SSN]", text)
    redacted = re.sub(r"\b\d{4} \d{4} \d{4} \d{4}\b", "[REDACTED CARD]", redacted)
    redacted = re.sub(r"\b\d{4} \d{6} \d{5}\b", "[REDACTED CARD]", redacted)
    redacted = re.sub(r"\b(cv[vc]|cid)\s*\d{3,4}\b", "CVV [REDACTED]", redacted, flags=re.IGNORECASE)
    redacted = re.sub(r"(payment|card number|credit card|ssn)[^.,;]*", r"\1 [REDACTED]", redacted, flags=re.IGNORECASE)
    return redacted
