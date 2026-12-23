"""Sentence ranker trained from TextRank weak labels and seven input features."""
import re
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from rouge_score import rouge_scorer
from ai_service.text_processing import sentences, tokenize, tfidf, cosine


def sentence_features(text):
    parts=sentences(text)
    matrix,_=tfidf(parts)
    center=np.asarray(matrix.mean(axis=0)).ravel() if parts else np.array([])
    keyword=set(tokenize(text))
    result=[]
    for i, part in enumerate(parts):
        tokens=tokenize(part)
        row=matrix[i].toarray().ravel()
        result.append([len(tokens),i/max(1,len(parts)-1),float(row.mean()) if row.size else 0,
            len(set(tokens)&keyword)/max(1,len(tokens)),
            int(bool(re.search(r'\b(is|are|refers to|means)\b',part,re.I))),
            int(bool(re.search(r'\d',part))),cosine(row,center) if row.size else 0])
    return np.asarray(result,dtype=float).reshape(-1,7)


def textrank_scores(text):
    parts=sentences(text)
    if not parts:return np.array([])
    matrix,_=tfidf(parts)
    similarity=np.array([[cosine(matrix[i],matrix[j]) if i!=j else 0 for j in range(len(parts))] for i in range(len(parts))])
    totals=similarity.sum(axis=1)
    transition=np.divide(similarity,totals[:,None],out=np.zeros_like(similarity),where=totals[:,None]!=0)
    score=np.full(len(parts),1/len(parts))
    for _ in range(20):score=.15/len(parts)+.85*transition.T@score
    return score


def fit_ranker(notes):
    xs=[]; ys=[]
    for note in notes:
        x=sentence_features(note); y=textrank_scores(note)
        xs.extend(x);ys.extend(y)
    model=HistGradientBoostingRegressor(random_state=42,max_iter=40,max_depth=3)
    model.fit(xs,ys)
    return model,len(ys)


def summarize(model,text,k=6):
    parts=sentences(text)
    if not parts:return []
    scores=model.predict(sentence_features(text))
    return [parts[i] for i in sorted(np.argsort(scores)[-min(k,len(parts)):])]


def evaluate(model, heldout, references):
    scorer=rouge_scorer.RougeScorer(['rouge1','rougeL'],use_stemmer=True)
    measured={'trained':{'rouge1':[],'rougeL':[]},'lead':{'rouge1':[],'rougeL':[]}}
    for text,reference in zip(heldout,references):
        for label,candidate in [('trained',' '.join(summarize(model,text,3))),('lead',' '.join(sentences(text)[:3]))]:
            scores=scorer.score(reference,candidate)
            for name in ('rouge1','rougeL'): measured[label][name].append(scores[name].fmeasure)
    return {label:{name:float(np.mean(values)) for name,values in metrics.items()} for label,metrics in measured.items()}
