def chunk_text(text, chunk_size=500):
    lines = [
        " ".join(line.split())
        for line in text.splitlines()
        if line.strip() and line.strip() != "|"
    ]

    blocks = []
    i = 0

    while i < len(lines):
        if lines[i].endswith("|") and len(lines[i]) > 20 and i + 2 < len(lines):
            blocks.append(("\n".join(lines[i:i + 3]), True))
            i += 3

        else:
            blocks.append((lines[i], False))
            i += 1

    chunks = []
    current = []
    current_length = 0

    for block, is_project in blocks:
        if is_project and current:
            chunks.append("\n".join(current))
            current = []
            current_length = 0

        if len(block) > chunk_size:
            if current:
                chunks.append("\n".join(current))
                current = []
                current_length = 0

            words = block.split()
            piece = []
            piece_length = 0

            for word in words:
                extra = len(word) + (1 if piece else 0)

                if piece and piece_length + extra > chunk_size:
                    chunks.append(" ".join(piece))
                    piece = []
                    piece_length = 0
                    extra = len(word)

                piece.append(word)
                piece_length += extra

            if piece:
                current = [" ".join(piece)]
                current_length = len(current[0])

            continue

        extra = len(block) + (1 if current else 0)

        if current and current_length + extra > chunk_size:
            chunks.append("\n".join(current))
            current = []
            current_length = 0

        current.append(block)
        current_length += len(block) + (1 if len(current) > 1 else 0)

    if current:
        chunks.append("\n".join(current))

    return chunks