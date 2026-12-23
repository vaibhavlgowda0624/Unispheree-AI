"""Deterministic deadline planner with event exclusion and optional explanation."""
from datetime import date, timedelta
from typing import Literal
from pydantic import Field, model_validator
from ai_service.schemas import Model, Identifier, Question
from ai_service.llm.groq_client import GroqError


class Task(Model):
    id: Identifier
    title: Question
    subject: str = 'General'
    type: Literal['assignment', 'exam', 'revision']
    dueDate: date
    estimatedHours: float = Field(gt=0, le=10000)
    difficulty: int = Field(ge=1, le=5)
    confidence: int = Field(ge=1, le=5)


class Event(Model):
    date: date


class PlanRequest(Model):
    tasks: list[Task] = Field(max_length=200)
    hoursPerDay: float = Field(gt=0, le=24)
    today: date
    events: list[Event] = Field(default_factory=list, max_length=1000)
    explain: bool = False

    @model_validator(mode='after')
    def validate_tasks(self):
        if len({t.id for t in self.tasks}) != len(self.tasks):
            raise ValueError('Task IDs must be unique.')
        if any((t.dueDate - self.today).days > 3650 for t in self.tasks):
            raise ValueError('Planning horizon cannot exceed ten years.')
        return self


class Explanation(Model):
    explanation: str = Field(min_length=1, max_length=2000)


def build_plan(request):
    blocked = {event.date for event in request.events}
    used, slots, warnings, totals = {}, [], [], {}
    def priority(task):
        days = max(1, (task.dueDate-request.today).days)
        return task.difficulty * (6-task.confidence) * (1+3/days) * (1.5 if task.type == 'revision' else 1)
    for task in sorted(request.tasks, key=priority, reverse=True):
        need = task.estimatedHours
        day = request.today
        while day < task.dueDate and need > 1e-9:
            available = request.hoursPerDay - used.get(day, 0)
            if day not in blocked and available > 1e-9:
                hours = min(need, available)
                slots.append({'date': day.isoformat(), 'taskId': task.id, 'title': task.title, 'hours': hours})
                used[day] = used.get(day, 0) + hours
                totals[task.subject] = totals.get(task.subject, 0) + hours
                need -= hours
            day += timedelta(days=1)
        if need > 1e-9:
            warnings.append(f'{task.title}: {need:.2f} hours cannot fit before {task.dueDate.isoformat()}.')
    slots.sort(key=lambda slot: slot['date'])
    return {'slots': slots, 'warnings': warnings, 'per_subject_hours': totals, 'source': 'local'}


def install_routes(application):
    from fastapi import Request

    @application.post('/planner/build')
    async def planner(payload: PlanRequest, request: Request):
        result = build_plan(payload)
        if payload.explain:
            result['explanation'] = ('Higher difficulty, lower confidence and closer deadlines receive priority. '
                'Revision tasks receive extra weight. Registered event days are excluded. '
                'Review any overflow warnings and adjust your available hours or workload.')
            try:
                explanation = await request.app.state.groq.ask(
                    'Explain this already-computed study schedule in 3-5 short lines. '
                    'Do not alter the schedule or invent allocated hours.', result, Explanation)
                result['explanation'] = explanation.explanation
                result['source'] = 'groq'
            except GroqError:
                pass
        return result
