def chunk_text(text, chunk_size=500, overlap=50):
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be between 0 and chunk_size")

    lines = [
        " ".join(line.split())
        for line in text.splitlines()
        if line.strip() and line.strip() != "|"
    ]

    blocks = []
    i = 0

    while i < len(lines):
        if (
            lines[i].endswith("|")
            and len(lines[i]) > 20
            and i + 2 < len(lines)
        ):
            blocks.append(("\n".join(lines[i:i + 3]), True))
            i += 3

        else:
            blocks.append((lines[i], False))
            i += 1

    def split_text(content):
        result = []
        start = 0

        while start < len(content):
            end = min(start + chunk_size, len(content))

            if end < len(content):
                split_at = content.rfind(" ", start, end)

                if split_at > start:
                    end = split_at

            piece = content[start:end].strip()

            if piece:
                result.append(piece)

            if end >= len(content):
                break

            next_start = max(start + 1, end - overlap)

            if (
                next_start < len(content)
                and not content[next_start - 1].isspace()
            ):
                boundary = next_start

                while (
                    boundary <= end
                    and not content[boundary].isspace()
                ):
                    boundary += 1

                if boundary <= end:
                    next_start = boundary + 1

                else:
                    next_start = end + 1

            start = next_start

        return result

    chunks = []
    current = []

    def save_current():
        if current:
            content = "\n".join(current)
            chunks.extend(split_text(content))
            current.clear()

    for block, is_project in blocks:
        if is_project:
            save_current()

            if len(block) <= chunk_size:
                chunks.append(block)

            else:
                chunks.extend(split_text(block))

            continue

        candidate = "\n".join(current + [block])

        if len(candidate) <= chunk_size:
            current.append(block)

        else:
            save_current()
            current.append(block)

    save_current()

    return chunks
