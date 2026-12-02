
import time

from app.features.ai.llm.client import get_llm

llm = get_llm()

start = time.perf_counter()

try:
    response = llm.invoke("Reply with only the word: OK")
    print("Response:", response.content)
finally:
    elapsed = time.perf_counter() - start
    print(f"LLM response time: {elapsed:.2f} seconds")
