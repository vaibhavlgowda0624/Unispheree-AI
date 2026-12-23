from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator
from ai_service.config import settings

Source = Literal['local', 'groq']
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)]
Question = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=settings.limits['max_question_chars'])]


class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class Candidate(Model):
    id: Identifier
    question: Question
    subject: str | None = None

    @field_validator('subject')
    @classmethod
    def known_subject(cls, value):
        if value is not None and value not in settings.subjects:
            raise ValueError('Subject must be one of the six configured subjects.')
        return value


class SimilarRequest(Model):
    question: Question
    subject: str
    candidates: list[Candidate] = Field(max_length=settings.limits['max_candidates'])
    top_n: int = Field(default=settings.thresholds['top_n'], ge=1, le=settings.limits['max_top_n'], strict=True)

    @field_validator('subject')
    @classmethod
    def known_subject(cls, value):
        if value not in settings.subjects:
            raise ValueError('Subject must be one of the six configured subjects.')
        return value

    @model_validator(mode='after')
    def unique_ids(self):
        if len({c.id for c in self.candidates}) != len(self.candidates):
            raise ValueError('Candidate IDs must be unique.')
        return self


class SimilarItem(Model):
    id: str
    cosine: float
    llm_duplicate: bool | None = None
    llm_confidence: float | None = None
    source: Source


class SimilarResponse(Model):
    similar: list[SimilarItem]
    source: Source


class Item(Model):
    type: Literal['lost', 'found']
    description: Question
    keywords: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]] = Field(default_factory=list, max_length=50)


class OtherItem(Item):
    id: Identifier


class MatchRequest(Model):
    item: Item
    others: list[OtherItem] = Field(max_length=settings.limits['max_candidates'])
    threshold: float = Field(default=settings.thresholds['t_match'], ge=0, le=1)

    @model_validator(mode='after')
    def unique_ids(self):
        if len({c.id for c in self.others}) != len(self.others):
            raise ValueError('Item IDs must be unique.')
        return self


class Match(Model):
    id: str
    score: float
    source: Literal['local'] = 'local'


class MatchResponse(Model):
    matches: list[Match]
    source: Literal['local'] = 'local'


class ExtractionResponse(Model):
    text: str
    pages: int | None
    chars: int
    source: Literal['local'] = 'local'


class HealthResponse(Model):
    status: Literal['ok'] = 'ok'
    models_loaded: list[str] = Field(default_factory=list)
    groq_available: bool
    source: Literal['local'] = 'local'


class DuplicateJudgment(Model):
    id: Identifier
    duplicate: bool = Field(strict=True)
    confidence: float = Field(ge=0, le=1)


class DuplicateJudgments(Model):
    judgments: list[DuplicateJudgment] = Field(max_length=settings.limits['llm_candidates'])
