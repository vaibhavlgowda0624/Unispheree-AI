from ai_service.planner import PlanRequest, build_plan


def test_priority_clashes_overflow_and_subject_totals():
    request = PlanRequest.model_validate({'today':'2026-12-12','hoursPerDay':2,
        'events':[{'date':'2026-12-13'}], 'tasks':[
        {'id':'low','title':'Read','subject':'DBMS','type':'assignment','dueDate':'2026-12-15','estimatedHours':3,'difficulty':1,'confidence':5},
        {'id':'high','title':'Revise','subject':'Python','type':'revision','dueDate':'2026-12-15','estimatedHours':3,'difficulty':5,'confidence':1}]})
    result = build_plan(request)
    assert result['slots'][0]['taskId'] == 'high'
    assert all(s['date'] != '2026-12-13' for s in result['slots'])
    assert result['per_subject_hours'] == {'Python':3, 'DBMS':1}
    assert len(result['warnings']) == 1
    assert sum(s['hours'] for s in result['slots']) == 4
