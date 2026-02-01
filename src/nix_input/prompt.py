from typing import Literal, get_args


def user_prompt[T: str](prompt: str, choices: tuple[T], default: T) -> str:
    assert default in choices, "Default is not in choices"
    assert all([c.islower() for c in choices]), "Choice vals must be lowercase"
    valid = {c[0:i]: c.lower() for c in choices for i in range(1, len(c) + 1)}
    choice_str = "/".join(
        [c[0].upper() if c == default else c[0].lower() for c in choices]
    )
    print(prompt)
    while True:
        choice_raw = input(f"Please answer [{choice_str}]\n").lower()
        if choice_raw == "":
            return valid[default]
        elif choice := valid.get(choice_raw):
            return choice
        else:
            print(f"Invalid choice {choice_raw}, try again.")


YN = Literal["yes", "no"]
YND = Literal["yes", "no", "diff"]


def user_prompt_yn(prompt: str) -> str:
    default: YN = "no"
    return user_prompt(prompt, get_args(YN), default)


def user_prompt_ynd(prompt: str) -> str:
    default: YND = "diff"
    return user_prompt(prompt, get_args(YND), default)
