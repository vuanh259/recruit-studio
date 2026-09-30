"""Local, deterministic AI stand-ins. No provider calls or trained model required."""

import hashlib
import math
import re

from langchain_core.messages import AIMessage

from src.models.cv import CVSkill, PersonalInfo, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD

SKILLS = ("Python", "SQL", "PostgreSQL", "FastAPI", "Docker", "AWS", "React", "TypeScript", "JavaScript",
          "Java", "Git", "Kubernetes", "Machine Learning", "RAG", "LangChain", "PyTorch")


def demo_skills(text):
    return [skill for skill in SKILLS if re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.I)]


class DemoLLM:
    def __init__(self, schema=None):
        self.schema = schema

    def with_structured_output(self, schema):
        return DemoLLM(schema)

    async def ainvoke(self, messages):
        text = str(messages[-1].content)
        source = text.split("\n\n", 1)[-1].strip()
        if self.schema is StructuredCV:
            email = re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", source)
            return StructuredCV(
                personal_info=PersonalInfo(full_name=source.splitlines()[0], email=email[0] if email else None),
                skills=[CVSkill(name=skill) for skill in demo_skills(source)],
                professional_summary="[DEMO] Trích xuất từ khóa để kiểm tra luồng, chưa dùng model thật.",
            )
        if self.schema is StructuredJD:
            return StructuredJD(
                job_title=source.splitlines()[0],
                required_skills=[SkillRequirement(name=skill) for skill in demo_skills(source)],
                summary="[DEMO] Tiêu chí thử nghiệm từ từ khóa trong JD.",
            )
        if self.schema is not None:
            return self.schema(explanation="[DEMO] Kết quả thử luồng từ bộ chấm điểm xác định; chưa dùng model AI thật.")
        context = text.split("CONTEXT:\n", 1)
        answer = ("[DEMO — chưa dùng model thật] Trích đoạn tài liệu truy xuất:\n" + context[1][:1800]
                  if len(context) == 2 else "[DEMO] Backend AI đang chạy giả lập, không gọi dịch vụ model.")
        return AIMessage(content=answer)


class DemoEmbeddings:
    """Hash tokens into a separate 64-dimensional demo vector space."""

    def embed_query(self, text):
        vector = [0.0] * 64
        for token in re.findall(r"\w+", text.casefold()):
            index = int.from_bytes(hashlib.sha256(token.encode()).digest()[:4], "big") % len(vector)
            vector[index] += 1.0
        if not any(vector):
            vector[0] = 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector]

    async def aembed_query(self, text):
        return self.embed_query(text)

    async def aembed_documents(self, texts):
        return [self.embed_query(text) for text in texts]
