from starlette.concurrency import run_in_threadpool
from ai_service.config import settings
from ai_service.llm.groq_client import GroqError
from ai_service.schemas import DuplicateJudgments, Match, MatchResponse, SimilarItem, SimilarResponse
from ai_service.text_processing import cosine, jaccard, tfidf, tokenize


def lostfound(request):
    def terms(item):
        return set(tokenize(' '.join([item.description, *item.keywords])))
    query = terms(request.item)
    matches = [Match(id=other.id, score=jaccard(query, terms(other)))
               for other in request.others if other.type != request.item.type]
    matches = [match for match in matches if match.score >= request.threshold]
    matches.sort(key=lambda match: match.score, reverse=True)
    return MatchResponse(matches=matches)


def local_similar(question, candidates):
    matrix, _ = tfidf([question, *(candidate.question for candidate in candidates)])
    scored = [(candidate, cosine(matrix[0], matrix[index + 1])) for index, candidate in enumerate(candidates)]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored


async def similar(request, groq):
    candidates = [candidate for candidate in request.candidates if candidate.subject in (None, request.subject)]
    if not candidates:
        return SimilarResponse(similar=[], source='local')
    scored = await run_in_threadpool(local_similar, request.question, candidates)
    shortlist = [(candidate, score) for candidate, score in scored if score >= settings.thresholds['llm_candidate_min']][:settings.limits['llm_candidates']]
    judgments = {}
    if shortlist and groq.available:
        data = {'subject': request.subject, 'question': request.question,
                'candidates': [{'id': c.id, 'question': c.question} for c, _ in shortlist]}
        try:
            result = await groq.ask('Judge whether each candidate asks the same question as the query. '
                'Return one judgment per candidate ID, duplicate true/false and confidence from 0 to 1. '
                'Shared topic alone does not mean duplicate.', data, DuplicateJudgments)
            ids = [j.id for j in result.judgments]
            if len(ids) != len(set(ids)) or set(ids) != {c.id for c, _ in shortlist}:
                raise GroqError('Groq candidate IDs do not match the request.')
            judgments = {j.id: j for j in result.judgments}
        except GroqError:
            judgments = {}
    matches = []
    for candidate, score in scored:
        judgment = judgments.get(candidate.id)
        llm_match = judgment is not None and judgment.duplicate and judgment.confidence >= settings.thresholds['llm_duplicate_min']
        if score >= settings.thresholds['t_dup'] or llm_match:
            matches.append(SimilarItem(id=candidate.id, cosine=score,
                llm_duplicate=judgment.duplicate if judgment else None,
                llm_confidence=judgment.confidence if judgment else None,
                source='groq' if judgment else 'local'))
    return SimilarResponse(similar=matches[:request.top_n], source='groq' if judgments else 'local')
