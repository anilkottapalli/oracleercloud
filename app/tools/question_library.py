from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List


class QuestionLibrary:
    def __init__(self, library_json_path: str):
        self.library_json_path = library_json_path
        self._data = self._load_library()
        self._questions: List[Dict] = self._data.get("questions", [])

    def _load_library(self) -> Dict:
        path = Path(self.library_json_path)
        if not path.exists():
            return {"total_questions": 0, "questions": []}
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def summary(self) -> Dict[str, object]:
        return {
            "total_questions": self._data.get("total_questions", 0),
            "modules": self._data.get("modules", {}),
        }

    def search(self, query: str, module_hint: str | None = None, limit: int = 5) -> Dict[str, object]:
        q_tokens = set(self._tokenize(query))
        results: List[Dict[str, object]] = []
        for item in self._questions:
            module = item.get("module", "")
            if module_hint and module.lower() != module_hint.lower():
                finance_hint = module_hint.lower() in {"finance", "gl"} and module == "GL"
                if not finance_hint:
                    continue
            text = item.get("question", "")
            tokens = set(self._tokenize(text))
            overlap = len(q_tokens & tokens)
            if overlap == 0 and query.lower() not in text.lower():
                continue
            score = overlap
            if item.get("intent_id") and item["intent_id"].lower() in query.lower():
                score += 3
            if module_hint and (module.lower() == module_hint.lower() or (module == "GL" and module_hint.lower() == "finance")):
                score += 2
            results.append({"score": score, **item})
        results.sort(key=lambda r: (-int(r["score"]), int(r.get("global_rank", 999999))))
        return {
            "query": query,
            "module_hint": module_hint,
            "total_matches": len(results),
            "matches": results[:limit],
        }
