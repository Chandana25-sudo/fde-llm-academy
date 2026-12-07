# Module 01 · Python for TypeScript developers

> **Phase:** Python  ·  **Time:** ~8 h  ·  **Needs:** module 00 (setup, `uv`)  ·  **API key:** not required
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- translate everyday TypeScript (arrays, objects, destructuring, template strings, `?.`, `??`) into idiomatic Python, and back
- explain `==` vs `is`, truthiness and `None`, and say why `x or default` is not `x ?? default`
- write list / dict / set comprehensions and a generator, and know when a plain loop reads better
- write functions with `*args`, `**kwargs` and keyword-only parameters, and dodge the mutable-default trap
- write a decorator (with and without arguments) and say what `@something` really does
- read a small class with dunder methods (`__repr__`, `__eq__`, `__iter__`, `__enter__`)
- create a project with `uv`, explain what a virtual environment is, and recognise the five classic gotchas

> [!NOTE]
> **Why an FDE cares:** on day two at a customer you will be handed a 300-line script written by
> their data scientist. It has `@retry` on the functions, `**kwargs` forwarded three layers deep, a
> dozen comprehensions, and `if not result:` that quietly treats `0` as "missing". You do not need
> to *love* Python to be useful; you need to read it fast, spot the traps, and change it without
> breaking it. This module is that fluency, mapped onto what you already know.

---

## 1. Syntax at a glance

Python has the same ideas as TypeScript with less punctuation. **Indentation is the block**, a
colon opens it, and there are no semicolons or braces.

| TypeScript | Python | Note |
|---|---|---|
| `const x = 1; let y = 2;` | `x = 1` / `y = 2` | no declaration keyword; assignment creates the name |
| `if (a && !b \|\| c) { … }` | `if a and not b or c:` | `and` `or` `not` are words |
| `cond ? a : b` | `a if cond else b` | the conditional expression |
| `for (const x of xs)` | `for x in xs:` | works on anything iterable |
| `for (let i = 0; i < n; i++)` | `for i in range(n):` | `range` is lazy |
| `for (const [k, v] of Object.entries(o))` | `for k, v in d.items():` | unpacking in the loop header |
| `switch (x) { case … }` | `match x: case …:` | structural pattern matching, 3.10+ |
| `` `Hi ${name}, ${n.toFixed(2)}` `` | `f"Hi {name}, {n:.2f}"` | f-strings can format: `{n:,.2f}`, `{x!r}`, `{x = }` |
| `// comment` | `# comment` | docstrings (`"""…"""`) document functions |
| `try { } catch (e) { } finally { }` | `try: … except E as e: … finally: …` | module 03 goes deep |
| `throw new Error("x")` | `raise ValueError("x")` | |
| `typeof x === "string"` | `isinstance(x, str)` | |
| `x ** 2`, `Math.floor(a / b)` | `x ** 2`, `a // b` | `/` is always a float; `//` floors |

```python
# type hints are optional but expected (module 02)
def greet(name: str, shout: bool = False) -> str:
    message = f"Hello, {name}"
    return message.upper() if shout else message
```

## 2. Equality, `None` and truthiness

This is where TypeScript habits cause real bugs.

| Idea | TypeScript | Python |
|---|---|---|
| strict value equality | `===` | `==` (never coerces `"1" == 1` → `False`) |
| deep equality of arrays/objects | no operator (`lodash.isEqual`) | `==` already compares lists and dicts by content |
| same object in memory | `===` on objects | `is` |
| missing value | `null` **and** `undefined` | only `None` |
| "is it missing?" | `x == null` | `x is None` |
| default if missing | `x ?? 3` | `3 if x is None else x` (there is **no** `??`) |
| default if falsy | `x \|\| 3` | `x or 3` (treats `0`, `""`, `[]` as missing!) |
| optional chaining | `a?.b?.c` | `d.get("b")`, `getattr(o, "b", None)`, `(d.get("b") or {}).get("c")` |
| missing key | `undefined` | `d["k"]` raises `KeyError`; `d.get("k")` returns `None` |
| falsy values | `0 "" null undefined NaN false` | `0 0.0 "" [] {} () set() None False` |

```mermaid
flowchart TD
    Q["What are you checking?"] --> A{"Is it None, True or False?"}
    A -->|yes| IS["use is / is not<br/>x is None"]
    A -->|no| B{"Compare by value,<br/>identity or membership?"}
    B -->|same value| EQ["use ==<br/>a == b"]
    B -->|same object| ID["use is<br/>rare: sentinels, caches"]
    B -->|is it inside?| IN["use in<br/>key in mapping"]
```

> [!WARNING]
> `if not retries:` is true when `retries` is `0`, `None` **or** `""`. If `0` is a legal value (zero
> retries, price zero, empty-string note), write `if retries is None:`. This single habit prevents
> a whole class of "it ignores my setting when it's 0" bugs.

## 3. Data structures

```mermaid
flowchart LR
    subgraph TS["TypeScript / JavaScript"]
        T1["Array"]
        T2["object literal"]
        T3["Map"]
        T4["Set"]
        T5["readonly tuple"]
        T6["class instance"]
    end
    subgraph PY["Python"]
        P1["list"]
        P2["dict"]
        P3["dict<br/>any hashable key"]
        P4["set"]
        P5["tuple"]
        P6["class or dataclass"]
    end
    T1 --> P1
    T2 --> P2
    T3 --> P3
    T4 --> P4
    T5 --> P5
    T6 --> P6
```

| | TypeScript | Python |
|---|---|---|
| **list** | `xs.push(1)`, `xs.length`, `xs.at(-1)` | `xs.append(1)`, `len(xs)`, `xs[-1]` |
| slice | `xs.slice(1, 3)` | `xs[1:3]`, `xs[::2]`, `xs[::-1]` |
| copy-and-sort | `xs.toSorted((a, b) => a - b)` | `sorted(xs)`; `xs.sort()` sorts **in place** and returns `None` |
| **dict** | `{ a: 1 }`, `o.a`, `o["a"]` | `{"a": 1}`, `d["a"]` (no dot access) |
| keys/values/entries | `Object.keys(o)` … | `d.keys()`, `d.values()`, `d.items()` |
| merge | `{ ...a, ...b }` | `{**a, **b}` or `a \| b` |
| **Map** | `new Map([[k, v]])` | a plain `dict` (keys can be tuples, numbers, anything hashable) |
| **Set** | `new Set(xs)`, `.has(x)` | `set(xs)`, `x in s`; also `a & b`, `a \| b`, `a - b` |
| **tuple** | `[1, "a"] as const` | `(1, "a")`: immutable, hashable, great as a dict key |
| count things | `reduce` into an object | `collections.Counter(xs)` |
| default values | `o[k] ??= []` | `d.setdefault(k, [])` or `collections.defaultdict(list)` |

**Destructuring and spread**

| TypeScript | Python |
|---|---|
| `const [a, b] = pair` | `a, b = pair` |
| `const [first, ...rest] = xs` | `first, *rest = xs` |
| `const { name, age } = user` | `name, age = user["name"], user["age"]` (no object destructuring) |
| `[a, b] = [b, a]` | `a, b = b, a` |
| `[...xs, ...ys]` | `[*xs, *ys]` or `xs + ys` |
| `f(...args)` | `f(*args)` |
| `f({ ...opts, x: 1 })` | `f(**opts, x=1)` |

## 4. Comprehensions: filter + map in one expression

A **comprehension** builds a list, dict or set from another iterable. Read it as English:
*"the square of n, for each n in numbers, if n is even."*

![A comprehension is filter + map in one line](assets/m01-comprehension-pipeline.svg)

1. `for n in numbers` walks the source one item at a time.
2. The trailing `if` is the **filter**: odd numbers are dropped.
3. The expression at the **front** is the **map**: it runs on each survivor.
4. The result is a brand-new list. `( … )` would give a lazy generator, `{ … }` a set or dict.

```python
squares = [n * n for n in numbers if n % 2 == 0]  # list
lengths = {w: len(w) for w in words}  # dict
initials = {w[0].lower() for w in words}  # set
total = sum(len(w) for w in words)  # generator: nothing is built
```

> [!TIP]
> Comprehensions are the idiom, not a trick. But if a comprehension needs two `for` clauses *and* an
> `if`, or you have to re-read it, write a loop with a good variable name instead. Readability wins.

## 5. Functions

```python
# name: positional-only (everything before /)      greeting: has a default
# *tags: extra positionals, as a tuple             punctuation: keyword-only (after *tags)
# **extra: unknown keywords, as a dict
def describe(name, /, greeting="Hello", *tags, punctuation="!", **extra): ...
```

| Feature | TypeScript | Python |
|---|---|---|
| default value | `(x = 1)` | `(x=1)`; evaluated **once**, at `def` time |
| rest parameters | `(...args)` | `(*args)` → a tuple |
| options object | `({ a, b }: Opts)` | keyword arguments: `f(a=1, b=2)`; `**kwargs` → a dict |
| keyword-only | n/a | everything after a bare `*`: `def f(a, *, b)` forces `f(1, b=2)` |
| spread at call | `f(...xs)` | `f(*xs, **opts)` |
| anonymous function | `x => x * 2` | `lambda x: x * 2` (one expression only; prefer `def`) |
| overloads | declared types | none; use defaults, `*args`, or `functools.singledispatch` |

### The mutable-default trap

![The mutable-default trap](assets/m01-mutable-default.svg)

1. When `def` executes, Python evaluates the default `[]` **once** and keeps that single list.
2. Call 1 appends to the shared list.
3. Call 2 gets the **same** list, which already holds `'a'`.
4. State leaks between calls.
5. The fix: default to `None` and create the list inside the function.

```python
def add_item(item, bucket=None):  # ✅
    bucket = [] if bucket is None else bucket
    bucket.append(item)
    return bucket
```

## 6. Closures and decorators

A **closure** is an inner function that remembers variables of its outer function. A **decorator**
is a function that takes a function and returns a wrapped replacement, applied with `@`.

![A decorator wraps your function](assets/m01-decorator-wraps.svg)

1. At definition time `@timed` runs once and rebinds the name `fetch` to its inner wrapper.
2. You call `fetch(url)`, but the name now points at the wrapper.
3. **Before:** the wrapper starts a stopwatch (or logs, or checks a cache).
4. It calls the original with the same arguments.
5. The original returns a value.
6. **After:** the wrapper stops the stopwatch (or retries, or logs).
7. It returns the result. The caller never noticed.

```python
import functools, time


def timed(fn):
    @functools.wraps(fn)  # keep fn's name and docstring
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            wrapper.last_seconds = time.perf_counter() - start

    return wrapper


@timed  # exactly:  fetch = timed(fetch)
def fetch(url): ...
```

A decorator **with arguments** (`@retry(attempts=3)`) is one level deeper: `retry(...)` returns the
decorator. You will write one in exercise 8, and meet this pattern everywhere: `@app.get("/x")` in
FastAPI, `@pytest.fixture`, `@functools.cache`, `@dataclass`.

Name lookup follows the **LEGB** rule, which also explains the late-binding gotcha (section 10):

```mermaid
flowchart LR
    N["name used in code"] --> L["Local<br/>this function"]
    L --> E["Enclosing<br/>outer functions"]
    E --> G["Global<br/>this module"]
    G --> B["Built-in<br/>len, print, range"]
    B --> X["NameError"]
```

## 7. Iterators and generators

Anything you can put after `for … in` is an **iterable**. A **generator** is a function that
`yield`s values one at a time and **pauses** between them, so it can describe huge or infinite
sequences without building them.

![A generator runs only when asked](assets/m01-generator-lazy.svg)

1. The loop asks for a value; until now the generator body had not run at all.
2. The body runs until it reaches the first `yield`.
3. `yield` hands back a value and **pauses** the function, local variables and all.
4. Your loop body runs with that value.
5. Next iteration: the generator resumes exactly where it paused.
6. It yields the second value and pauses again.
7. A third request resumes it once more.
8. The function ends, so `StopIteration` is raised; `for` hides it and exits cleanly.

```python
def chunks_of_two(items):
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == 2:
            yield batch  # pause here; resume on the next request
            batch = []
    if batch:
        yield batch
```

> [!TIP]
> A generator is **single-use**: iterate it twice and the second pass is empty. Reading a file with
> `for line in f:` is a generator too, which is why you can process a 10 GB log in constant memory.
> Exercise 7 (`chunked`) is exactly what you use to send 10,000 records to an API 100 at a time.

## 8. Classes and dunder methods

There is no `new`, no `this`, no `private`. Methods take `self` explicitly, and **dunder** (double
underscore) methods are how your class plugs into the language.

| You write | Python calls | TypeScript flavour |
|---|---|---|
| `Money(5)` | `__init__(self, cents)` | `constructor` |
| `print(m)` / `f"{m}"` | `__str__` | `toString()` |
| `repr(m)`, shown in logs and lists | `__repr__` | `util.inspect` (always write this one) |
| `a == b` | `__eq__` (define `__hash__` too) | no equivalent |
| `a + b`, `a < b` | `__add__`, `__lt__` | no operator overloading |
| `len(x)`, `for i in x`, `x[0]`, `i in x` | `__len__`, `__iter__`, `__getitem__`, `__contains__` | `Symbol.iterator` |
| `if x:` | `__bool__` (or `__len__`) | no equivalent |
| `with x as y:` | `__enter__` / `__exit__` | `try/finally`, `using` |
| `x(...)` | `__call__` | callable objects |
| `@property` | getter without `()` | `get dollars()` |

A leading underscore (`_items`) means "private by convention", not a lock. Module 02 shows
`@dataclass`, which writes `__init__`, `__repr__` and `__eq__` for you.

## 9. Modules, packages, virtual environments, `uv`

A **module** is a `.py` file; a **package** is a folder of modules. `import json` loads a module once
and caches it. Run `python file.py` and `__name__` is `"__main__"`; import the same file and it is
the module's name, which is why scripts end with `if __name__ == "__main__":`.

A **virtual environment** (`.venv`) is `node_modules` plus the Node version, in one folder: its own
interpreter and its own installed packages, so two projects never fight. **`uv`** is the `npm` +
`nvm` of modern Python: it creates the venv, installs from a lockfile and runs commands in it.

```mermaid
flowchart LR
    C["git clone<br/>or uv init"] --> S["uv sync<br/>creates .venv, installs from uv.lock"]
    S --> R["uv run python app.py"]
    S --> T["uv run pytest"]
    A["uv add httpx"] --> L["pyproject.toml<br/>and uv.lock updated"]
    L --> S
```

| npm / Node | Python with `uv` |
|---|---|
| `package.json` | `pyproject.toml` |
| `package-lock.json` | `uv.lock` |
| `node_modules/` | `.venv/` |
| `npm install` | `uv sync` |
| `npm install axios` | `uv add httpx` |
| `npm run test` / `npx vitest` | `uv run pytest` |
| `import x from "./x"` | `from x import y` / `import x` |

> [!WARNING]
> Never name your own file `json.py`, `random.py`, `typing.py` or `email.py`: Python finds *your*
> file first and the standard library import silently breaks. Never `pip install` into the system
> Python on a customer's machine: always a venv.

## 10. A taste of `async`

Module 04 covers it in depth. For now, only the map:

| TypeScript | Python |
|---|---|
| `async function f() { … }` | `async def f(): …` |
| `await p` | `await coro` |
| `Promise.all([a(), b()])` | `await asyncio.gather(a(), b())` |
| runs on the event loop automatically | you start it: `asyncio.run(main())` |
| calling `f()` starts the work | calling `f()` only creates a **coroutine**; nothing runs until awaited |

## 11. Common gotchas

| # | Gotcha | What happens | Do this |
|---|---|---|---|
| 1 | **Mutable default** | `def f(x, acc=[])` shares one list across calls | default `None`, build inside |
| 2 | **Late-binding closures** | `[lambda: i for i in range(3)]` returns `[2, 2, 2]` | `lambda i=i: i`, or `functools.partial` |
| 3 | **Integer division** | `7 / 2` is `3.5`; `7 // 2` is `3`; `-7 // 2` is `-4`; `round(2.5)` is `2` | `//` floors toward −∞; use `Decimal` or integer cents for money |
| 4 | **`is` vs `==`** | `a is b` checks identity; equal numbers/strings may or may not be the same object | `is` only for `None`, `True`, `False` |
| 5 | **Shallow vs deep copy** | `dict(d)`, `d.copy()`, `xs[:]`, `list(xs)` share inner objects | `copy.deepcopy(d)` |
| 6 | **In-place methods return `None`** | `xs = xs.sort()` makes `xs` `None` | `sorted(xs)` or call `xs.sort()` alone |
| 7 | **Truthiness** | `if not x` is true for `0` and `""` | `x is None` when `0` is a valid value |
| 8 | **Modifying while iterating** | deleting from a list during a `for` skips items | build a new list (comprehension) |
| 9 | **Floats** | `0.1 + 0.2 == 0.30000000000000004` | `math.isclose`, `Decimal` |
| 10 | **Shadowing the stdlib** | your `json.py` breaks `import json` | pick distinct file names |

Lesson 6 runs gotchas 3, 4, 5, 6 live so you see the actual output.

---

## 🧪 Run the lessons

Each lesson is a script that prints Python behaviour next to its TypeScript equivalent. Run them
in order, read the output, then edit a line and rerun.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/01_python_for_ts_devs/lesson_01_syntax_and_values.py` | f-strings, `==` vs `is`, `None`, truthiness, `or` vs `??` |
| 2 | `uv run python modules/01_python_for_ts_devs/lesson_02_data_structures.py` | list / dict / set / tuple, slicing, unpacking, comprehensions |
| 3 | `uv run python modules/01_python_for_ts_devs/lesson_03_functions.py` | `*args`/`**kwargs`, the mutable-default trap, late-binding closures |
| 4 | `uv run python modules/01_python_for_ts_devs/lesson_04_decorators_and_generators.py` | `@timed`, `@repeat(3)`, `functools.cache`, a lazy generator |
| 5 | `uv run python modules/01_python_for_ts_devs/lesson_05_classes_and_dunders.py` | `__repr__`, operators, container protocol, `with` |
| 6 | `uv run python modules/01_python_for_ts_devs/lesson_06_modules_and_gotchas.py` | venv detection, imports, shallow vs deep copy, `//`, `sort()` |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom, running the tests as you go:

```bash
uv run academy test 1        # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `dedupe_keep_order` | sets for membership, keyword-only `key=`, order preservation |
| 2 | `group_by` | `dict.setdefault`, returning a plain dict, `Object.groupBy` in Python |
| 3 | `word_frequencies` | `re`, `Counter`, sorting with a tuple key, deterministic output |
| 4 | `flatten` | recursion, `isinstance` with a tuple of types, strings are iterable |
| 5 | `merge_dicts` | deep vs shallow merge, `copy.deepcopy`, precedence, no mutation |
| 6 | `parse_key_values` | `str.partition`, `re.fullmatch`, why `int()` and `float()` are too permissive |
| 7 | `chunked` | generators, laziness, working on infinite input |
| 8 | `retry` | decorator factories, `functools.wraps`, injecting `sleep` for tests |

> [!TIP]
> The tests never sleep and never touch the network. `retry` takes a `sleep` argument precisely so a
> test can pass a fake: **inject the dependency** is the habit that makes LLM code testable later.

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> What does <code>[1, 2] == [1, 2]</code> return, and <code>[1, 2] is [1, 2]</code>?</summary>

`True` and `False`. `==` compares contents; `is` asks whether both names point at the **same
object**, and two list literals are two separate objects.
</details>

<details>
<summary><b>2.</b> A config has <code>retries: 0</code>. Why does <code>retries = cfg.get("retries") or 3</code> misbehave, and what is the fix?</summary>

`or` replaces *any* falsy value, and `0` is falsy, so zero retries silently becomes 3. Use
`retries = cfg.get("retries"); if retries is None: retries = 3` (the real `??`).
</details>

<details>
<summary><b>3.</b> What does this print, and why? <code>fs = [lambda: i for i in range(3)]; print([f() for f in fs])</code></summary>

`[2, 2, 2]`. Closures capture the **variable** `i`, not its value at that moment, and by the time
the lambdas run `i` is `2`. Freeze it with `lambda i=i: i`.
</details>

<details>
<summary><b>4.</b> Why is <code>def f(x, seen=[])</code> a bug, and how do you write it correctly?</summary>

The default list is created once, when `def` runs, so every call shares it. Use `seen=None` and
create `[]` inside the function when it is `None`.
</details>

<details>
<summary><b>5.</b> What does <code>@retry(attempts=3)</code> expand to?</summary>

`fn = retry(attempts=3)(fn)`: first call `retry` with the arguments, which returns a *decorator*,
then apply that decorator to the function. That is why decorator factories have three nested levels.
</details>

<details>
<summary><b>6.</b> You copy a config with <code>copy = dict(config)</code>, change <code>copy["tags"].append("x")</code>, and the original changes too. Why?</summary>

`dict(config)` is a **shallow** copy: the outer dict is new, but the inner list is the same object.
Use `copy.deepcopy(config)` (or build a new inner list on purpose).
</details>

## 🧭 FDE field notes

- **Read before you rewrite.** A customer script that "looks weird" usually encodes a real constraint.
  Run it, add a `print` or `breakpoint()`, and learn what it does before you improve it.
- **Check the Python version first.** `python --version` on the customer's machine decides whether
  `match`, `X | None` and `tomllib` exist. Pin the version in `pyproject.toml` and use `uv` so your
  handoff is reproducible.
- **Grep for `except:` and `except Exception: pass`.** Silent failures are the most common root
  cause in inherited code. Module 03 gives you the replacement.
- **Treat `if not x` as a smell** whenever `0`, `""` or `[]` could be valid. Ask which one the
  author meant; it is often a latent bug.
- **Prefer small, boring functions** (like the exercises here). They are easy to test, easy to
  explain to the customer's team, and easy for them to maintain after you leave.

## ➡ Next

[Module 02 · Types, dataclasses & Pydantic](../02_types_and_pydantic/README.md) — type hints,
`@dataclass`, `Enum`, `Protocol`, and Pydantic v2, "the zod of Python".
