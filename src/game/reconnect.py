RESUME_COMMAND = "resume"


def parse_resume_command(text: str) -> str | None:
    head, _, token = text.strip().partition(" ")
    if head.lower() != RESUME_COMMAND or not token.strip():
        return None
    return token.strip()
