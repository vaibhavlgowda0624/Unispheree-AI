"""Twelve reproducible negative families; the last three are fluent hard cases."""
import random

FAMILIES = ('lorem', 'gibberish', 'todo', 'spam', 'repeated_lines', 'truncated',
            'shuffled_words', 'keyword_stuffing', 'off_topic', 'wrong_facts',
            'template_filler', 'vague_padding')
HARD = {'wrong_facts', 'template_filler', 'vague_padding'}


def generate(text, subject, rng: random.Random):
    words = text.split()
    shuffled = words[:]
    rng.shuffle(shuffled)
    templates = {
        'lorem': 'Lorem ipsum dolor sit amet consectetur adipiscing elit. '*24,
        'gibberish': ' '.join(''.join(rng.choices('qzxvkj',k=rng.randrange(6,13))) for _ in range(120)),
        'todo': 'TODO placeholder: insert academic content here. '*20,
        'spam': 'Buy now, free money, click here for limited discount. '*20,
        'repeated_lines': ('This chapter is very important for everyone.\n'*20),
        'truncated': ' '.join(words[:12]),
        'shuffled_words': ' '.join(shuffled),
        'keyword_stuffing': ' '.join(words[:12])*12,
        'off_topic': 'My weekend trip included a train, a cafe, a market, and a film. '*22,
        'wrong_facts': (f'In {subject}, every operation is always correct without checking any condition. '
                        'A system can guarantee an answer by ignoring all inputs and returning the same value. '
                        'This is an efficient general algorithm because evidence is irrelevant. ')*9,
        'template_filler': (f'{subject} has several important aspects. First, this topic is significant. '
                            'Second, it has applications in many situations. The examples are useful, '
                            'and readers should learn more about the details. ')*12,
        'vague_padding': ('Many concepts are connected to other concepts in useful ways. '
                          'The process can be improved by considering different factors carefully. '
                          'Depending on the context, outcomes may vary and should be evaluated. ')*11,
    }
    return templates
