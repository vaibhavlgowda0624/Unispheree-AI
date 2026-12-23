from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
import pytest
from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from ai_service.config import settings
from ai_service.main import create_app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    with TestClient(create_app(api_key='')) as client:
        yield client


def test_health_truthful_and_no_cors(client):
    response = client.get('/health', headers={'Origin': 'https://untrusted.example'})
    assert response.json() == {'status': 'ok', 'models_loaded': ['integrity', 'subject'], 'groq_available': False, 'source': 'local'}
    assert 'access-control-allow-origin' not in response.headers
    assert client.get('/openapi.json').status_code == 200


def test_explicit_demo_cors_allows_only_local_web_origin(monkeypatch):
    monkeypatch.setenv('DEMO_CORS_ORIGIN', 'http://localhost:3000')
    with TestClient(create_app(api_key='')) as demo:
        allowed = demo.options('/summarize', headers={
            'Origin': 'http://localhost:3000',
            'Access-Control-Request-Method': 'POST',
        })
        denied = demo.options('/summarize', headers={
            'Origin': 'https://other.example',
            'Access-Control-Request-Method': 'POST',
        })
    assert allowed.headers['access-control-allow-origin'] == 'http://localhost:3000'
    assert 'access-control-allow-origin' not in denied.headers


def test_settings_read_single_source():
    config = json.loads((Path(__file__).resolve().parents[2] / 'config/platform.json').read_text())
    assert settings.thresholds == config['thresholds']


def test_lostfound_opposite_type_threshold_and_ranking(client):
    payload = {'item': {'type': 'lost', 'description': 'black umbrella library'}, 'others': [
        {'id': 'same', 'type': 'lost', 'description': 'black umbrella library'},
        {'id': 'best', 'type': 'found', 'description': 'black umbrella library'},
        {'id': 'partial', 'type': 'found', 'description': 'black umbrella'},
        {'id': 'none', 'type': 'found', 'description': 'blue backpack'}]}
    result = client.post('/lostfound/match', json=payload)
    assert result.status_code == 200
    assert [m['id'] for m in result.json()['matches']] == ['best', 'partial']
    assert result.json()['matches'][1]['score'] == pytest.approx(2/3)
    assert result.json()['source'] == 'local'


@pytest.mark.parametrize('path,payload', [
    ('/lostfound/match', {'item': {'type': 'lost', 'description': ' '}, 'others': []}),
    ('/doubts/similar', {'question': '', 'subject': 'DBMS', 'candidates': []}),
    ('/doubts/similar', {'question': 'question', 'subject': 'unknown', 'candidates': []}),
    ('/doubts/similar', {'question': 'question', 'subject': 'DBMS', 'top_n': 0, 'candidates': []}),
    ('/lostfound/match', {'item': {'type': 'lost', 'description': 'thing'}, 'others': [], 'threshold': 1.1}),
])
def test_validation_errors_are_clear_and_local(client, path, payload):
    response = client.post(path, json=payload)
    assert response.status_code == 422
    assert response.json()['source'] == 'local'
    assert response.json()['error']['code'] == 'VALIDATION_ERROR'


def test_doubts_matching_filters_subject_and_uses_config(client):
    result = client.post('/doubts/similar', json={'question': 'database normalization dependencies',
        'subject': 'DBMS', 'candidates': [
            {'id': 'yes', 'question': 'database normalization dependencies'},
            {'id': 'other', 'question': 'database normalization dependencies', 'subject': 'Machine Learning'},
            {'id': 'no', 'question': 'index tree lookup'}]})
    assert result.status_code == 200
    assert [r['id'] for r in result.json()['similar']] == ['yes']
    assert result.json()['similar'][0]['cosine'] == pytest.approx(1)
    assert result.json()['source'] == 'local'


def test_empty_candidates_and_stopwords_are_safe(client):
    for candidates in [[], [{'id': 'x', 'question': 'the and'}]]:
        result = client.post('/doubts/similar', json={'question': 'the and', 'subject': 'DBMS', 'candidates': candidates})
        assert result.json()['similar'] == []


def test_duplicate_candidate_ids_rejected(client):
    result = client.post('/doubts/similar', json={'question': 'normalization', 'subject': 'DBMS',
        'candidates': [{'id': 'x', 'question': 'first'}, {'id': 'x', 'question': 'second'}]})
    assert result.status_code == 422


@pytest.mark.parametrize('name', ['notes.txt', 'notes.md', 'notes.py'])
def test_extract_utf8_text(client, name):
    result = client.post('/extract', files={'file': (name, 'Python café functions.'.encode(), 'text/plain')})
    assert result.status_code == 200
    assert result.json() == {'text': 'Python café functions.', 'pages': 1, 'chars': 22, 'source': 'local'}


def test_extract_docx(client):
    document = Document()
    document.add_paragraph('Database normalization reduces redundancy.')
    document.add_table(rows=1, cols=1).cell(0, 0).text = 'Primary key'
    stream = BytesIO()
    document.save(stream)
    result = client.post('/extract', files={'file': ('notes.docx', stream.getvalue())})
    assert result.status_code == 200
    assert 'Primary key' in result.json()['text']
    assert result.json()['pages'] is None  # DOCX has no reliable rendered page count.


def pdf_bytes(text=None):
    writer = PdfWriter()
    page = writer.add_blank_page(width=400, height=400)
    if text:
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'),
                                 NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        stream = DecodedStreamObject()
        stream.set_data(f'BT /F1 12 Tf 30 300 Td ({text}) Tj ET'.encode())
        page[NameObject('/Contents')] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_real_pdf_extraction(client):
    result = client.post('/extract', files={'file': ('notes.pdf', pdf_bytes('Operating systems manage memory.'))})
    assert result.status_code == 200
    assert 'Operating systems manage memory.' in result.json()['text']
    assert result.json()['pages'] == 1


@pytest.mark.parametrize('name,data', [('empty.txt', b''), ('space.txt', b'   '), ('bad.pdf', b'not a pdf'),
    ('binary.txt', b'\x00\xff'), ('old.doc', b'legacy'), ('image.png', b'PNG'),
    ('empty.pdf', pdf_bytes()), ('fake.docx', b'not a zip')])
def test_extraction_rejects_unreadable_empty_unsupported(client, name, data):
    response = client.post('/extract', files={'file': (name, data)})
    assert response.status_code == 422
    assert response.json()['source'] == 'local'
    assert response.json()['error']['message']


def test_integrity_requires_owner(client):
    assert client.post('/integrity/scan', json={'text': 'hello'}).status_code == 422


def test_body_limits_apply_to_chunked_and_fixed_requests(client):
    data = b'x' * (settings.limits['json_body_bytes'] + 1)
    response = client.post('/doubts/similar', content=data)
    assert response.status_code == 413
    assert response.json()['source'] == 'local'
    response = client.post('/doubts/similar', content=iter([data[:100], data[100:]]))
    assert response.status_code == 413


def test_oversized_file_is_rejected(client):
    response = client.post('/extract', files={'file': ('notes.txt', b'x' * (settings.uploads['max_bytes'] + 1))})
    assert response.status_code == 413
    assert response.json()['source'] == 'local'


def test_docx_expansion_limit(client):
    from zipfile import ZIP_DEFLATED
    stream = BytesIO()
    with ZipFile(stream, 'w', compression=ZIP_DEFLATED) as archive:
        archive.writestr('word/document.xml', b'x' * (settings.limits['max_docx_expanded_bytes'] + 1))
    response = client.post('/extract', files={'file': ('notes.docx', stream.getvalue())})
    assert response.status_code == 422
    assert 'safety limit' in response.json()['error']['message']


def test_utf16_and_encrypted_pdf(client):
    response = client.post('/extract', files={'file': ('notes.txt', 'Memory management'.encode('utf-16'))})
    assert response.status_code == 200
    assert response.json()['text'] == 'Memory management'
    writer = PdfWriter()
    writer.add_blank_page(400, 400)
    writer.encrypt('test-password')
    stream = BytesIO()
    writer.write(stream)
    response = client.post('/extract', files={'file': ('notes.pdf', stream.getvalue())})
    assert response.status_code == 422
    assert 'Encrypted' in response.json()['error']['message']


def test_openapi_lists_only_p2_routes(client):
    paths = client.get('/openapi.json').json()['paths']
    assert set(paths) == {'/health', '/extract', '/doubts/similar', '/lostfound/match', '/planner/build', '/integrity/scan', '/subject/predict', '/summarize', '/flashcards', '/doubts/help'}
