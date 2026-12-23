from fastapi.testclient import TestClient
from ai_service.main import create_app

def test_study_endpoints_local():
    text=' '.join(['A stack is a last in first out structure. A queue is a first in first out structure. Trees contain nodes and edges.']*4)
    with TestClient(create_app(api_key='')) as client:
        assert client.post('/summarize',json={'text':'short'}).status_code==422
        summary=client.post('/summarize',json={'text':text}).json()
        assert summary['source']=='local' and summary['summary_sentences']
        cards=client.post('/flashcards',json={'text':text,'mode':'all'}).json()
        assert cards['cards'] and cards['source']=='local'
        result=client.post('/integrity/scan',json={'text':'Lorem ipsum '*30,'ownerId':'x'}).json()
        assert result['verdict']=='FAKE' and 'lorem_ipsum' in result['flags']
        result=client.post('/subject/predict',json={'text':'database normalization foreign keys joins'}).json()
        assert result['subject']=='DBMS' and result['source']=='local'
        result=client.post('/doubts/help',json={'question':'Why normalize?', 'subject':'DBMS','accepted_answers':[]}).json()
        assert result['cited_ids']==[] and result['source']=='local'

def test_doubt_help_retrieves_related_accepted_answer():
    with TestClient(create_app(api_key='')) as client:
        result=client.post('/doubts/help',json={
            'question':'How does database normalization reduce update anomalies?',
            'subject':'DBMS',
            'accepted_answers':[{'doubtId':'d1',
                'question':'How does normalization prevent update anomalies?',
                'answer':'Store each fact in one relation so an update cannot leave conflicting copies.'}],
        }).json()
        assert result['source']=='local'
        assert result['cited_ids']==['d1']
        assert 'conflicting copies' in result['suggestion']
