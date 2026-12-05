import asyncio, sys, time
from app.core.config import get_settings
from app.models.chat import ChatMessage, ChatRequest
from app.services.errors import LLMUnavailableError
from app.services.openai_compat import OpenAICompatAdapter

RETRIES, SECS, WORKERS = int(sys.argv[1]), int(sys.argv[2]), 4
OpenAICompatAdapter._RETRIES = RETRIES
cfg = get_settings()
cfg.openai_max_tokens = 16
a = OpenAICompatAdapter(cfg)
REQ = ChatRequest(conversation_id="p", messages=[ChatMessage(role="user", content="hi")])
res = []

async def worker(t0):
    while time.time() - t0 < SECS:
        s = time.time()
        try:
            [c async for c in a.stream(REQ)]
            res.append((s - t0, time.time() - s, None))
        except LLMUnavailableError as e:
            res.append((s - t0, time.time() - s, str(e)[:60]))
        await asyncio.sleep(0.2)

async def main():
    t0 = time.time()
    await asyncio.gather(*[worker(t0) for _ in range(WORKERS)])

asyncio.run(main())
bad = [r for r in res if r[2]]
print("retries", RETRIES, "total", len(res), "failed", len(bad))
for r in bad[:8]:
    print("t=%.1f dur=%.1f %s" % r)
print("slow ok (>2 s):", len([r for r in res if not r[2] and r[1] > 2]))
