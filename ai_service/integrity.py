"""Explainable advisory scoring using the trained bootstrap classifier."""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import re
import joblib
from fastapi import Request, HTTPException
from pydantic import Field
from ai_service.schemas import Model
from ai_service.study_tools import TextRequest, terms
from ai_service.text_processing import tokenize, sentences, tfidf, cosine, shingles, jaccard
from ai_service.config import settings
from ai_service.llm.groq_client import GroqError

@lru_cache
def models():
    root=Path(__file__).parent/'models/nlp'
    return joblib.load(root/'integrity.joblib'),joblib.load(root/'subject.joblib')

class Reference(Model):
    id:str
    title:str
    text:str=Field(max_length=settings.limits['max_text_chars'])
    ownerId:str

class Scan(TextRequest):
    ownerId:str
    references:list[Reference]=Field(default_factory=list,max_length=200)

class SubjectChoice(Model):
    subject:str

class Paraphrase(Model):
    paraphrase_likelihood:float=Field(ge=0,le=1)
    evidence_sentences:list[str]=Field(max_length=10)

def predict(text):
    _,tagger=models();probabilities=tagger.predict_proba([text])[0];index=probabilities.argmax()
    return {'subject':str(tagger.classes_[index]),'confidence':float(probabilities[index]),'source':'local'}

def scan(payload):
    classifier,_=models();text=payload.text;words=text.split();parts=sentences(text)
    chunks=[text[i:i+900] for i in range(0,len(text),900)]
    weights=[max(1,len(c.split())) for c in chunks]
    p=float(sum(p*w for p,w in zip(classifier.predict_proba(chunks)[:,1],weights))/sum(weights))
    flags=[]
    if len(words)<25:flags.append('too_short')
    if re.search(r'lorem ipsum',text,re.I):flags.append('lorem_ipsum')
    if re.search(r'\b(todo|placeholder|insert text here)\b',text,re.I):flags.append('placeholder')
    if re.search(r'\b(buy now|free money|click here|limited discount)\b',text,re.I):flags.append('spam')
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    if len(lines)>=3 and len(set(lines))/len(lines)<.5:flags.append('repeated_lines')
    counts=Counter(tokenize(text));tokens=list(counts.elements())
    gibberish=100*sum(not re.search('[aeiouy]',word) for word in tokens)/max(1,len(tokens))
    if gibberish>=60:flags.append('gibberish')
    references=[ref for ref in payload.references if ref.ownerId!=payload.ownerId][:settings.thresholds['max_refs']]
    overlap=[]
    for ref in references:
        matrix,_=tfidf([text,ref.text]);score=cosine(matrix[0],matrix[1]);shingle=jaccard(shingles(text),shingles(ref.text))
        matched=[]
        for sentence in parts:
            if any(jaccard(set(tokenize(sentence)),set(tokenize(other)))>=settings.thresholds['sentence_match'] for other in sentences(ref.text)):
                matched.append(sentence)
        if score or shingle or matched:
            overlap.append({'refId':ref.id,'title':ref.title,'cosine':score,'shingle_overlap':shingle,'matched_sentences':matched[:10]})
    overlap.sort(key=lambda value:value['cosine'],reverse=True)
    concepts=terms(text)
    academic=min(100,len(set(tokenize(text)))/max(1,len(words))*120)
    structure=min(100,30+10*len(parts)+10*text.count('\n\n'))
    matrix,_=tfidf(parts)
    coherence=100*sum(cosine(matrix[i],matrix[i+1]) for i in range(len(parts)-1))/max(1,len(parts)-1)
    originality=100*(1-max((x['shingle_overlap'] for x in overlap),default=0))
    quality=.45*academic+.25*structure+.2*coherence+.1*originality
    score=100*(.8*p+.2*quality/100)
    verdict='REAL' if p>=settings.thresholds['t_real_p'] and score>=settings.thresholds['t_real_score'] else 'SUSPICIOUS' if p>=settings.thresholds['t_susp_p'] else 'FAKE'
    if flags:verdict='FAKE';score=min(score,settings.thresholds['forced_fake_cap'])
    return {'verdict':verdict,'p_real':p,'score':score,'sub_scores':{'academic':academic,'structure':structure,'coherence':coherence,'originality':originality,'gibberish_penalty':gibberish},'flags':flags,'concepts':concepts,'predicted_subject':predict(text)['subject'],'preview':text[:1000],'overlap':overlap,'paraphrase':None,'source':'local'}

def install_routes(app):
    @app.post('/subject/predict')
    async def subject(payload:TextRequest,request:Request):
        result=predict(payload.text)
        if result['confidence']<.5:
            try:
                choice=await request.app.state.groq.ask('Choose exactly one subject from the supplied allowed subjects.',{'text':payload.text,'allowed_subjects':list(settings.subjects)},SubjectChoice)
                if choice.subject in settings.subjects:
                    result['subject']=choice.subject;result['source']='groq'
            except GroqError:pass
        return result

    @app.post('/integrity/scan')
    async def integrity(payload:Scan,request:Request):
        from starlette.concurrency import run_in_threadpool
        result=await run_in_threadpool(scan,payload)
        if result['overlap']:
            selected={entry['refId'] for entry in result['overlap'][:3]}
            try:
                judgment=await request.app.state.groq.ask('Advisory only: assess whether the submission paraphrases or copies the reference excerpts. Return likelihood and short evidence sentences. Do not determine the academic verdict.',{'submission':payload.text[:6000],'references':[ref.model_dump() for ref in payload.references if ref.id in selected]},Paraphrase,smart=True)
                result['paraphrase']=judgment.model_dump();result['source']='groq'
            except GroqError:pass
        return result
