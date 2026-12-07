"""Lesson 1 -- syntax, equality, None and truthiness: what looks familiar but is not.

    uv run python modules/01_python_for_ts_devs/lesson_01_syntax_and_values.py

Each step prints Python behaviour next to the TypeScript habit it replaces.
"""

from academy.runner import header, note, run, step


def main() -> None:
    header(
        "Lesson 1 - Syntax, equality, None, truthiness",
        "No braces. No semicolons. Careful with ==.",
    )

    step("Indentation IS the block (a colon opens it, 4 spaces fill it)")
    for n in range(3):
        if n % 2 == 0:
            print(f"  {n} is even")  # f"..." is a template literal: `${n} is even`
        else:
            print(f"  {n} is odd")
    note("TS: for (let n = 0; n < 3; n++) { ... }   Python: for n in range(3):")

    step("f-strings: template literals that can also format")
    name, price, ratio = "Acme", 1234.5, 0.256
    print(f"  {name!r:>8} | {price:,.2f} | {ratio:.1%} | {price = }")
    note("`{x!r}` is repr(x); `{x:,.2f}` formats; `{x = }` prints the expression AND its value.")

    step("== compares VALUES, `is` compares IDENTITY (there is no ===)")
    a, b, c = [1, 2], [1, 2], None
    a2 = a
    print("  a == b:", a == b, "   a is b:", a is b, "   a is a2:", a is a2)
    print("  '1' == 1:", "1" == 1, "   1 == 1.0:", 1 == 1.0, "   True == 1:", True == 1)
    note("== never coerces '1' to 1 (so it feels like ===), and it deep-compares lists and dicts.")
    note(
        "Use `is` for exactly three things: None, True, False. Write `x is None`, never `x == None`."
    )

    step("None is null AND undefined (there is only one)")
    config = {"retries": 0, "name": ""}
    print("  config.get('missing'):", config.get("missing"))
    print("  config.get('missing', 'default'):", config.get("missing", "default"))
    try:
        config["missing"]
    except KeyError as exc:
        print("  config['missing'] raises:", repr(exc))
    note(
        "Square-bracket access raises KeyError (strict); d.get(key) is the `?.` / `?? default` of dicts."
    )

    step("Truthiness: empty containers are FALSY (in JS, [] and {} are truthy!)")
    for value in [0, 0.0, "", "0", [], [0], {}, None]:
        print(f"  {value!r:>5} -> {'truthy' if value else 'falsy'}")

    step("`or` is `||`, not `??` -- it treats 0 and '' as missing")
    retries = config["retries"]
    print("  retries or 3         :", retries or 3, "   <- wrong: 0 retries became 3")
    print("  3 if retries is None else retries:", 3 if retries is None else retries)
    note(
        "`??` has no operator. Spell it out with `is None` whenever 0, '' or False are legal values."
    )

    step("Optional chaining: there is no `?.`, so use .get and `or {}`")
    user = {"profile": None}
    city = ((user.get("profile") or {}).get("address") or {}).get("city", "unknown")
    print("  city:", city)
    note("TS: const city = user.profile?.address?.city ?? 'unknown'")


if __name__ == "__main__":
    run(main)
