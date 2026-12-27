from types import SimpleNamespace
from google.genai import types
from backend.genie import stream_response
from backend import commerce


def test_streamed_tool_conversation(tmp_path, monkeypatch):
    monkeypatch.setattr(commerce, 'DB', tmp_path / 'chat.db')
    commerce.initialize()
    monkeypatch.setenv('GEMINI_API_KEY', 'test-only')
    turns = []

    def generate_content_stream(**kwargs):
        turns.append(kwargs['contents'])
        if len(turns) == 1:
            part = types.Part.from_function_call(name='view_cart', args={})
        else:
            part = types.Part(text='Your cart is empty.')
        content = types.Content(role='model', parts=[part])
        return iter([types.GenerateContentResponse(candidates=[types.Candidate(content=content)])])

    import google.genai
    monkeypatch.setattr(google.genai, 'Client', lambda **kwargs: SimpleNamespace(
        models=SimpleNamespace(generate_content_stream=generate_content_stream)))
    events = list(stream_response([{'role': 'user', 'content': 'Show my cart'}]))
    assert [e['type'] for e in events] == ['trace', 'text']
    assert events[-1]['text'] == 'Your cart is empty.'
    assert len(turns) == 2
