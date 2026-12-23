"""Train small bootstrap models; metrics describe only this limited corpus."""
import json
from pathlib import Path
import random
import joblib
import numpy as np
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.preprocessing import StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer
from ai_service.training.features import StyleFeatures
from ai_service.training.fakes import generate, HARD
from ai_service.training.ranker import fit_ranker, evaluate
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, roc_auc_score, confusion_matrix, f1_score

ROOT=Path(__file__).resolve().parents[1]
FACTS={
'Python Programming':['Functions encapsulate reusable behavior and accept arguments.','Lists are mutable ordered collections.','Dictionaries map hashable keys to values.','Exceptions propagate until a matching handler catches them.','Generators yield values lazily and preserve execution state.','Classes combine state and methods while inheritance reuses behavior.'],
'DBMS':['Primary keys uniquely identify relational rows.','Foreign keys preserve referential integrity between related tables.','Normalization decomposes relations according to functional dependencies.','Transactions provide atomicity consistency isolation and durability.','B tree indexes organize keys to accelerate ordered searches.','Joins combine rows using a specified matching condition.'],
'Operating Systems':['Processes have independent virtual address spaces.','Threads in a process share memory and resources.','Virtual memory maps virtual pages to physical frames.','Scheduling allocates processor time among runnable tasks.','Mutual exclusion protects shared critical sections.','Deadlock requires circular waiting among competing resource holders.'],
'Data Structures':['Stacks remove the most recently inserted element first.','Queues remove the earliest inserted element first.','Binary search requires sorted data and halves the search interval.','Hash tables map keys to buckets using a hash function.','Balanced search trees maintain logarithmic height.','Graphs represent vertices and edges between related entities.'],
'Computer Networks':['TCP provides reliable ordered delivery of a byte stream.','UDP transmits datagrams without guaranteeing delivery.','IP routes packets between networks using addresses.','DNS maps domain names to resource records.','TLS authenticates endpoints and encrypts transported data.','Congestion control adjusts sending rate to network conditions.'],
'Machine Learning':['Supervised learning fits mappings from labeled examples.','Cross validation estimates generalization using held out partitions.','Regularization discourages overly complex fitted functions.','Gradient descent updates parameters to reduce a loss function.','Precision measures the fraction of predicted positives that are correct.','Recall measures the fraction of actual positives recovered.'],
'Mathematics':['A derivative describes a local rate of change.','An integral accumulates a quantity over an interval.','Matrix multiplication combines rows with columns using dot products.','Conditional probability restricts the sample space to a known event.','Eigenvectors preserve their direction under a linear transformation.','A proof establishes a claim using justified logical steps.']}

def train():
    random.seed(42)
    texts=[]; labels=[]; groups=[]; subjects=[]; genuine=[]; families=[]
    for subject,facts in FACTS.items():
        for index,fact in enumerate(facts):
            context=('When studying this idea, I start with a small example and identify the input, the operation, and the output. '
                     'Next I check the assumptions that make the statement true, because an example without its assumptions can be misleading. '
                     'I compare the result with a related concept, then work through a counterexample to see where the rule stops applying. '
                     'For an exam answer I would define the term, explain the mechanism, and include one concrete consequence. '
                     'This makes the note useful when I revisit it after a few days instead of relying on a memorized phrase. ')
            related=' '.join(facts[(index+j)%len(facts)] for j in range(1,6))
            conclusion=('I finally check the terminology against the worked steps, since a correct definition is only useful when it predicts the behavior of a real example. ')
            text=f'{subject}: Study note {index+1}\n\n{fact}\n\n{related}\n\n{context}{conclusion}{fact}'
            path=ROOT/'data/notes'/subject.replace(' ','_')/f'{index+1}.txt'
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf-8')
            group=len(genuine); genuine.append(text);subjects.append(subject)
            # Five overlapping windows preserve approximately 900 characters
            # while keeping all windows from a note in the same CV group.
            window=min(900,len(text));last=max(0,len(text)-window)
            for offset in np.linspace(0,last,5,dtype=int):
                texts.append(text[offset:offset+window]); labels.append(1);groups.append(group);families.append('real')
            generated=list(generate(text,subject,random.Random(42+group)).items())
            for family,sample in generated[(group%2)*6:(group%2+1)*6]:
                texts.append(sample);labels.append(0);groups.append(group);families.append(family)
    model=Pipeline([('features',FeatureUnion([
        ('word',TfidfVectorizer(ngram_range=(1,2),max_features=4000)),
        ('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),max_features=4000)),
        ('style',Pipeline([('measure',StyleFeatures()),('scale',StandardScaler())]))
    ])),('classifier',LogisticRegression(class_weight='balanced',max_iter=500,random_state=42))])
    probabilities=cross_val_predict(model,texts,labels,groups=groups,cv=GroupKFold(5),method='predict_proba')[:,1]
    predicted=probabilities>=.5
    precision,recall,f1,_=precision_recall_fscore_support(labels,predicted,average='binary',zero_division=0)
    hard=np.array([name in HARD for name in families]); fake_predicted=np.asarray(predicted)
    metrics={'integrity':{'accuracy':accuracy_score(labels,predicted),'precision':precision,'recall':recall,'f1':f1,'roc_auc':roc_auc_score(labels,probabilities),'confusion_matrix':confusion_matrix(labels,predicted).tolist(),
              'hard_fake_recall':float(np.mean(~fake_predicted[hard])),'sections':len(texts),'real_sections':sum(labels),'fake_sections':len(labels)-sum(labels)},
             'limitations':['Corpus notes use shared explanatory templates rather than fully independent handwritten notes.','Real sections are strongly overlapping 900-character windows from 42 source notes.','Synthetic fake classification is not a real-world validity estimate.']}
    model.fit(texts,labels)
    selected=[(t,s) for t,s in zip(genuine,subjects) if s!='Mathematics']
    subject_model=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(3,5)),CalibratedClassifierCV(LinearSVC(random_state=42),cv=3))
    heldout_subjects=[s for _,s in selected]
    predicted_subjects=cross_val_predict(subject_model,[t for t,_ in selected],heldout_subjects,cv=3)
    metrics['subject']={'accuracy':accuracy_score(heldout_subjects,predicted_subjects),'macro_f1':f1_score(heldout_subjects,predicted_subjects,average='macro')}
    subject_model.fit([t for t,s in selected],[s for t,s in selected])
    heldout=genuine[-8:]
    references=[
        'Cross validation tests generalization on held out examples and regularization controls model complexity.',
        'Gradient descent updates parameters to reduce loss; precision and recall measure different classification errors.',
        'A derivative is a local rate of change, while an integral accumulates quantity over an interval.',
        'Matrix multiplication uses row-column dot products and eigenvectors retain direction after a linear transformation.',
        'Conditional probability conditions on an event and a proof establishes a conclusion through justified steps.',
        'Derivatives measure change; integration measures accumulation; probability changes under known evidence.',
        'Eigenvectors preserve direction under a linear map and proof requires logically justified claims.',
        'Mathematics studies rates, accumulation, matrix operations and conditional probability through logical proof.',
    ]
    ranker,weak_labels=fit_ranker(genuine[:-8])
    metrics['summarizer']={'weak_supervision_sentences':weak_labels,'heldout_notes':len(heldout),**evaluate(ranker,heldout,references)}
    output=ROOT/'models/nlp';output.mkdir(parents=True,exist_ok=True)
    joblib.dump(model,output/'integrity.joblib');joblib.dump(subject_model,output/'subject.joblib');joblib.dump(ranker,output/'ranker.joblib')
    (output/'metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    print(json.dumps(metrics,indent=2))

if __name__=='__main__':train()
