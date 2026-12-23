"""Local study tools with validated optional Groq enhancement."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import joblib
import re
from fastapi import Request, HTTPException
from pydantic import Field
from ai_service.schemas import Model
from ai_service.text_processing import tokenize, sentences, tfidf, cosine, shingles, jaccard
from ai_service.config import settings
from ai_service.llm.groq_client import GroqError
from ai_service.training.ranker import sentence_features

@lru_cache(maxsize=1)
def trained_ranker():
    return joblib.load(Path(__file__).parent / 'models/nlp/ranker.joblib')

class TextRequest(Model):
    text: str = Field(min_length=1, max_length=settings.limits['max_text_chars'])

class SummaryRequest(TextRequest):
    k: int = Field(default=settings.thresholds['summary_k'], ge=1, le=12)
    mode: str = Field(default='extractive', pattern='^(extractive|abstractive)$')

class Summary(Model):
    summary_sentences: list[str] = Field(min_length=1, max_length=12)

class CardsRequest(TextRequest):
    mode: str = Field(default='cloze', pattern='^(cloze|qa|mcq|all)$')
    max_cards: int = Field(default=8, ge=1, le=12)

class Card(Model):
    type: str = Field(pattern='^(cloze|qa|mcq)$')
    question: str = Field(min_length=1, max_length=2000)
    answer: str = Field(min_length=1, max_length=2000)
    options: list[str] | None = None

class Cards(Model):
    cards: list[Card] = Field(max_length=12)

class Accepted(Model):
    doubtId: str
    question: str
    answer: str

class HelpRequest(Model):
    question: str = Field(min_length=1, max_length=5000)
    subject: str
    accepted_answers: list[Accepted] = Field(max_length=200)

class HelpResponse(Model):
    suggestion: str
    cited_ids: list[str]

def terms(text):
    return [word for word, count in Counter(tokenize(text)).most_common(12)]

def rank_sentences(text):
    parts = sentences(text)
    matrix, _ = tfidf(parts)
    if not parts:
        return [], []
    centroid = matrix.mean(axis=0)
    import numpy as np
    center = np.asarray(centroid).ravel()
    try:
        scores = trained_ranker().predict(sentence_features(text))
    except (FileNotFoundError, ValueError):
        scores = [cosine(matrix[i].toarray().ravel(), center) for i in range(len(parts))]
    return parts, sorted(range(len(parts)), key=lambda i: scores[i], reverse=True)

def local_cards(text, maximum, mode):
    parts, ranked = rank_sentences(text)
    keywords = terms(text)
    result, seen = [], set()
    for index in ranked:
        sentence = parts[index]
        definition = re.match(r'(.{2,80}?)\s+(?:is|are|refers to)\s+(.+)', sentence, re.I)
        keyword = next((key for key in keywords if re.search(r'\b'+re.escape(key)+r'\b', sentence, re.I)), None)
        if not keyword:
            continue
        question = re.sub(r'\b'+re.escape(keyword)+r'\b', '_____', sentence, count=1, flags=re.I)
        card = {'type':'cloze', 'question':question, 'answer':keyword}
        if mode in ('qa', 'all') and definition:
            card = {'type':'qa', 'question':'What is '+definition[1].strip()+'?', 'answer':definition[2].strip()}
        elif mode == 'mcq':
            alternatives = [key for key in keywords if key != keyword][:3]
            if len(alternatives) < 3:
                continue
            card = {'type':'mcq', 'question':question, 'answer':keyword, 'options':sorted([keyword,*alternatives])}
        elif mode == 'qa':
            card = {'type':'qa', 'question':'Which concept completes this statement: '+question, 'answer':keyword}
        if card['question'] not in seen:
            result.append(card)
            seen.add(card['question'])
        if len(result) >= maximum:
            break
    return result

def install_routes(app):
    @app.post('/summarize')
    async def summarize(payload: SummaryRequest, request: Request):
        if len(payload.text.split()) < 60:
            raise HTTPException(422, 'too short')
        parts, ranked = rank_sentences(payload.text)
        selected = [parts[i] for i in sorted(ranked[:payload.k])]
        source = 'local'
        if payload.mode == 'abstractive':
            try:
                result = await request.app.state.groq.ask('Summarize only the supplied academic text. Return at most '+str(payload.k)+' sentences.', {'text':payload.text}, Summary, smart=True)
                selected, source = result.summary_sentences[:payload.k], 'groq'
            except GroqError:
                pass
        return {'summary_sentences':selected, 'key_terms':terms(payload.text), 'words_analysed':len(payload.text.split()), 'source':source}

    @app.post('/flashcards')
    async def flashcards(payload: CardsRequest, request: Request):
        result = local_cards(payload.text, payload.max_cards, payload.mode)
        source = 'local'
        if payload.mode != 'cloze':
            try:
                generated = await request.app.state.groq.ask('Create grounded study flashcards of type '+payload.mode+'. MCQ cards must have four distinct options and answer must equal one option. Use only facts in the data.', {'text':payload.text,'max_cards':payload.max_cards}, Cards)
                valid = [c.model_dump(exclude_none=True) for c in generated.cards if c.type != 'mcq' or (c.options and len(set(c.options)) == 4 and c.answer in c.options)]
                if valid:
                    result, source = valid[:payload.max_cards], 'groq'
            except GroqError:
                pass
        return {'cards':result, 'source':source}

    @app.post('/doubts/help')
    async def help_doubt(payload: HelpRequest, request: Request):
        candidates = payload.accepted_answers
        if not candidates:
            return {'suggestion':'AI suggestion, not a faculty answer: No accepted answers are available. Ask faculty for help.', 'cited_ids':[], 'source':'local'}
        query_terms = set(tokenize(payload.question))
        overlaps = [len(query_terms & set(tokenize(answer.question))) for answer in candidates]
        ranked = sorted(range(len(candidates)), key=lambda i: overlaps[i], reverse=True)[:3]
        chosen = [candidates[i] for i in ranked if overlaps[i] > 0]
        if not chosen:
            return {'suggestion':'AI suggestion, not a faculty answer: No relevant accepted answers were retrieved.', 'cited_ids':[], 'source':'local'}
        ids = [answer.doubtId for answer in chosen]
        suggestion = '\n'.join('['+answer.doubtId+'] '+answer.answer for answer in chosen)
        source = 'local'
        try:
            generated = await request.app.state.groq.ask('Answer the question grounded ONLY in these accepted answers. Cite their doubt IDs. If evidence is insufficient say so.', {'question':payload.question,'accepted_answers':[a.model_dump() for a in chosen]}, HelpResponse, smart=True)
            if generated.cited_ids and set(generated.cited_ids) <= set(ids):
                suggestion, ids, source = generated.suggestion, generated.cited_ids, 'groq'
        except GroqError:
            pass
        return {'suggestion':'AI suggestion, not a faculty answer:\n'+suggestion, 'cited_ids':ids, 'source':source}
