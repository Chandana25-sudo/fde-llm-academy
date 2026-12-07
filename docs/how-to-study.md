# How to study with this repo

The course is built so that *doing* is the main activity. These habits make the difference between
"I read it" and "I can do it in front of a customer".

```mermaid
flowchart TD
    A["Skim the diagrams first<br/>2 minutes"] --> B["Read the lecture<br/>with the animations"]
    B --> C["Run the lesson,<br/>predict the output first"]
    C --> D["Implement the exercise<br/>no peeking, 45 min box"]
    D --> E{"Stuck?"}
    E -->|"yes"| F["Hint, then docstring,<br/>then solution"]
    E -->|"no"| G["Tests green"]
    F --> G
    G --> H["Teach it back,<br/>out loud"]
    H --> I["Redo the hardest exercise<br/>from memory tomorrow"]
```

## The five habits

1. **Predict, then run.** Before each lesson, guess what it will print. Being wrong is where the learning is.
2. **Time-box exercises.** 45 minutes stuck → read the hint → still stuck → read `solutions.py`, close it, and rewrite from memory. Never just copy.
3. **Teach it back.** After a module, explain it out loud (to a rubber duck, a friend, or a voice memo) as if to a customer. Where you stumble is what to reread.
4. **Space it out.** Redo the hardest exercise the next day, and again a week later. Use [`animations.md`](animations.md) for a 10-minute revision pass.
5. **Break things on purpose.** Change a lesson: remove a field, send bad input, set `max_tokens=5`. Watching it fail teaches you the failure modes you will meet on a customer call.

## Using an AI assistant as your tutor — well

Good uses:
- "Quiz me on module 07 — one question at a time, wait for my answer."
- "Here is my `Conversation.say` and the failing test output. Don't fix it; ask me a question that leads me to the bug."
- "Explain this stack trace as if I were new to Python, with a TypeScript analogy."
- "Play a sceptical customer for the discovery call in `fde/simulations/`" (or use `uv run academy roleplay`).

Poor uses:
- Pasting the exercise and asking for the answer. The tests will go green and you will have learned nothing.
- Believing API details from memory. Check the installed SDK (`inspect.signature(...)`) or the docs — models, parameters and prices change.

## When to move on

You are ready for the next module when you can: pass the tests, answer the Checkpoint without scrolling up,
and explain the module's main idea in two sentences. If not, do one more pass — it is faster than building on sand.

## A weekly rhythm (10 hours)

| Block | Time | What |
|---|---:|---|
| Learn | 2 × 2 h | lecture + lessons for the week's modules |
| Build | 2 × 2 h | exercises and tests |
| Review | 1 h | quiz, teach-back, update `notes/` |
| FDE | 1 h | read one `fde/` guide; do one roleplay or template |
