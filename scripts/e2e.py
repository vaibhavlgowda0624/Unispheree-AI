"""Run labelled acceptance cases against a seeded local stack; report failures honestly."""
import os
import time
import statistics
import json
import uuid
from pathlib import Path
from io import BytesIO
import httpx
from dotenv import load_dotenv
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)
base = os.getenv('API_BASE_URL', 'http://localhost:8080')
password = os.environ.get('SEED_DEMO_PASSWORD')
if not password:
    raise SystemExit('SEED_DEMO_PASSWORD is required; seed and start the stack first.')
results, latency = [], {}

def check(name, action):
    try:
        action()
        results.append((name, 'PASS', ''))
    except Exception as exc:
        results.append((name, 'FAIL', type(exc).__name__))

with httpx.Client(base_url=base, timeout=90) as client:
    tokens = {}
    def request(method, path, role=None, **kwargs):
        headers = {'Authorization': 'Bearer ' + tokens[role]} if role else {}
        start = time.perf_counter()
        response = client.request(method, path, headers=headers, **kwargs)
        latency.setdefault(path, []).append((time.perf_counter() - start) * 1000)
        return response
    def login(role):
        response = request('POST', '/api/auth/login', json={'email': role + '@unisphere.example', 'password': password})
        response.raise_for_status()
        tokens[role] = response.json()['idToken']
    for role in ('student', 'faculty', 'admin', 'superadmin'):
        check('Login ' + role, lambda role=role: login(role))
    def status(method, path, expected, role=None, **kwargs):
        response = request(method, path, role, **kwargs)
        assert response.status_code == expected, response.status_code
    check('Invalid login', lambda: status('POST', '/api/auth/login', 401, json={'email':'student@unisphere.example','password':'incorrect-password'}))
    check('Student denied user administration', lambda: status('GET','/api/users',403,'student'))
    check('Blank doubt rejected', lambda: status('POST','/api/doubts',422,'student',json={'question':'','subject':'DBMS'}))
    check('Blank lost item rejected', lambda: status('POST','/api/lostfound',422,'student',json={'type':'lost','description':''}))
    for path in ('/api/events','/api/clubs','/api/notes','/api/assignments','/api/doubts','/api/notifications','/api/dashboard/overview'):
        check('Read ' + path, lambda path=path: status('GET',path,200,'student'))
    check('Short summary rejected', lambda: status('POST','/api/summarize',422,'student',json={'text':'Too short.','mode':'extractive','k':6}))
    check('Empty file rejected', lambda: status('POST','/api/integrity/scan',422,'student',files={'file':('empty.txt',b'')}))
    check('FCM token registration', lambda: status('PATCH','/api/auth/profile',200,'student',json={'fcmToken':'emulator-test-token'}))
    check('Admin list users', lambda: status('GET','/api/users',200,'admin'))

    unique = uuid.uuid4().hex[:8]
    created = {}
    def create_event_and_join():
        event = request('POST', '/api/events', 'admin', json={
            'title': 'E2E workshop ' + unique, 'description': 'Acceptance test event',
            'date': '2030-02-20T10:00:00+05:30', 'venue': 'Test room'})
        event.raise_for_status()
        created['event'] = event.json()['id']
        joined = request('POST', f"/api/events/{created['event']}/join", 'student')
        joined.raise_for_status()
        assert 'demo-student' in joined.json()['joined']
    check('TC04 Event create and join', create_event_and_join)
    check('TC06 Student upload denied', lambda: status('POST', '/api/notes', 403, 'student',
        data={'title':'Forbidden','subject':'DBMS'}, files={'file':('note.txt',b'Valid text')}))
    def assert_fake(text):
        response = request('POST', '/api/integrity/scan', 'faculty', json={'text': text})
        response.raise_for_status()
        assert response.json()['verdict'] == 'FAKE', response.json()['verdict']
    def genuine_pdf():
        note=(Path(__file__).resolve().parents[1]/'ai_service/data/notes/DBMS/1.txt').read_text(encoding='utf-8')
        writer=PdfWriter()
        page=writer.add_blank_page(width=612,height=792)
        font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),
            NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
        page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
        lines=[]
        words=note.replace('\n',' ').split()
        for start in range(0,len(words),10):
            line=' '.join(words[start:start+10]).replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
            lines.append(f'({line}) Tj T*')
        content='BT /F1 10 Tf 12 TL 40 740 Td '+' '.join(lines)+' ET'
        stream=DecodedStreamObject();stream.set_data(content.encode('latin-1'))
        page[NameObject('/Contents')]=writer._add_object(stream)
        output=BytesIO();writer.write(output)
        response=request('POST','/api/notes','faculty',data={'title':'Genuine DBMS '+unique,'subject':'DBMS',
            'visibility':'campus'},files={'file':('dbms.pdf',output.getvalue(),'application/pdf')})
        response.raise_for_status()
        assert response.json()['verdict']=='REAL', response.json()['verdict']
        created['note']=response.json()['id']
    def fake_upload_blocked():
        response=request('POST','/api/notes','faculty',data={'title':'Fake '+unique,'subject':'DBMS'},
            files={'file':('fake_python_notes.txt',b'Lorem ipsum dolor sit amet. '*40,'text/plain')})
        assert response.status_code==422,response.status_code
    def planner_case():
        event=request('POST','/api/events','admin',json={'title':'Planner conflict '+unique,
            'description':'Registered event exclusion','date':'2030-02-19T10:00:00+05:30','venue':'Test room'})
        event.raise_for_status()
        request('POST',f"/api/events/{event.json()['id']}/join",'student').raise_for_status()
        response = request('POST', '/api/planner/build', 'student', json={
            'tasks': [{'id':'overflow','title':'DBMS exam','type':'exam', 'subject':'DBMS',
                       'dueDate':'2030-02-21','estimatedHours':20,'difficulty':5,'confidence':1}],
            'hoursPerDay':1,'today':'2030-02-18',
            'events':[{'date':'2030-02-19'}], 'explain':False})
        response.raise_for_status()
        body=response.json()
        assert body['warnings'] and all(slot['date'] != '2030-02-19' for slot in body['slots'])
    def long_summary():
        text=' '.join(['Database normalization separates facts according to their functional dependencies.']*12)
        response=request('POST','/api/summarize','student',json={'text':text,'mode':'extractive','k':3})
        response.raise_for_status()
        assert response.json()['summary_sentences']
    def flashcards_case():
        text=' '.join(['A primary key is a unique identifier for a relational row.']*15)
        response=request('POST','/api/flashcards','student',json={'text':text,'mode':'cloze','max_cards':5})
        response.raise_for_status()
        assert response.json()['cards']
    def lost_found_case():
        lost=request('POST','/api/lostfound','student',json={'type':'lost','description':'Black umbrella at library',
            'keywords':['black','umbrella'],'location':'Library'})
        lost.raise_for_status()
        found=request('POST','/api/lostfound','student',json={'type':'found','description':'Black umbrella near library',
            'keywords':['black','umbrella'],'location':'Library'})
        found.raise_for_status()
        matches=request('GET',f"/api/lostfound/lost/{lost.json()['id']}/matches",'student')
        matches.raise_for_status()
        assert any(row.get('id')==found.json()['id'] for row in matches.json()['matches'])
    def doubt_case():
        similar=request('POST','/api/doubts/similar','student',json={'question':'Why does normalization reduce update anomalies?','subject':'DBMS'})
        similar.raise_for_status()
        assert similar.json().get('similar')
        asked=request('POST','/api/doubts','student',json={'question':'How does normalization prevent update anomalies? '+unique,
            'subject':'DBMS','tags':['normalization']})
        asked.raise_for_status()
        created['doubt']=asked.json()['id']
    def role_change_case():
        response=request('PATCH','/api/users/demo-student/role','admin',json={'role':'faculty'})
        response.raise_for_status()
        assert response.json()['role']=='faculty'
        restore=request('PATCH','/api/users/demo-student/role','admin',json={'role':'student'})
        restore.raise_for_status()
    check('TC09 Lorem ipsum FAKE', lambda: assert_fake('Lorem ipsum dolor sit amet. ' * 30))
    check('TC10 Gibberish FAKE', lambda: assert_fake('qzxvkj ' * 100))
    check('TC05 Faculty genuine PDF upload', genuine_pdf)
    check('TC09 Fake note publish blocked', fake_upload_blocked)
    check('TC12 Planner clash and overflow', planner_case)
    check('TC13 Long summary', long_summary)
    check('TC15 Flashcards generated', flashcards_case)
    check('TC07 Lost/Found match', lost_found_case)
    check('TC08 Similar doubt and ask', doubt_case)
    check('Role change by admin', role_change_case)

print('Case | Result | Detail')
for row in results:
    print(' | '.join(row))
timings = {path: {'samples': len(values), 'p50_ms': statistics.median(values),
                  'p95_ms': sorted(values)[max(0, int(len(values)*.95)-1)]}
           for path, values in latency.items()}
print(json.dumps({'timings':timings,'note':'Smoke samples only; these do not establish a production latency percentile.'},indent=2))
raise SystemExit(any(result == 'FAIL' for _, result, _ in results))
