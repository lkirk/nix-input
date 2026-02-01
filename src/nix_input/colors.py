class Term:
    use_colors: bool = True
    # NB: all colors are foreground
    _red: str = "\x1b[38;5;1m"
    _green: str = "\x1b[38;5;2m"
    _yellow: str = "\x1b[38;5;3m"
    _bold: str = "\x1b[1m"
    _uline: str = "\x1b[4m"
    _reset: str = "\x1b[0m"

    @staticmethod
    def style(styles: list[str] | str, string: str, reset: bool = True) -> str:
        if not Term.use_colors:
            return string
        match styles:
            case list():
                sty = "".join([getattr(Term, f"_{s}") for s in styles])
            case str():
                sty = getattr(Term, f"_{styles}")  # pyright:ignore[reportAny]
        return f"{sty}{string}{Term._reset if reset else ''}"

    @staticmethod
    def red(string: str, reset: bool = True):
        return Term.style("red", string, reset)

    @staticmethod
    def green(string: str, reset: bool = True):
        return Term.style("green", string, reset)

    @staticmethod
    def yellow(string: str, reset: bool = True):
        return Term.style("yellow", string, reset)

    @staticmethod
    def bold(string: str, reset: bool = True):
        return Term.style("bold", string, reset)

    @staticmethod
    def uline(string: str, reset: bool = True):
        return Term.style("uline", string, reset)
