import ast


CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

DEFINITIONS = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.ClassDef,
)


def sections(text: str, path: str):

    if path.lower().endswith(".py"):
        try:
            nodes = ast.parse(text).body

        except (SyntaxError, ValueError, RecursionError):
            nodes = []

    else:
        nodes = []

    lines = text.split("\n")

    cursor = 0

    for node in nodes:

        if not isinstance(node, DEFINITIONS):
            continue

        # Include decorators in function or class definitions
        first = (node.decorator_list or [node])[0].lineno - 1

        # Preserve imports, comments and global variables
        yield (
            cursor + 1,
            "",
            "\n".join(lines[cursor:first])
        )

        # Extract complete function or class
        yield (
            first + 1,
            node.name,
            "\n".join(lines[first:node.end_lineno])
        )

        cursor = node.end_lineno

    # Preserve remaining code and non-Python files
    yield (
        cursor + 1,
        "",
        "\n".join(lines[cursor:])
    )


def chunk_documents(documents: list[dict]) -> list[dict]:

    chunks = []

    for doc in documents:

        text = (
            doc["text"]
            .replace("\r\n", "\n")
            .replace("\r", "\n")
        )

        metadata = {
            key: value
            for key, value in doc.items()
            if key != "text"
        }

        for line, symbol, block in sections(text, doc["path"]):

            start = 0

            while start < len(block):

                end = min(start + CHUNK_SIZE, len(block))

                # Prefer splitting at line boundaries
                if end < len(block):

                    cut = block.rfind(
                        "\n",
                        start + CHUNK_SIZE // 2,
                        end
                    )

                    if cut != -1:
                        end = cut + 1

                part = block[start:end].rstrip("\n")

                if part.strip():

                    chunks.append(
                        {
                            "text": part,
                            "metadata": {
                                **metadata,
                                "symbol": symbol or "<file>",
                                "start_line": line,
                                "end_line": line + part.count("\n"),
                            }
                        }
                    )

                if end == len(block):
                    break

                # Maintain overlap between oversized chunks
                next_start = end - CHUNK_OVERLAP

                cut = block.find(
                    "\n",
                    next_start,
                    end - 1
                )

                if cut != -1:
                    next_start = cut + 1

                line += block.count("\n", start, next_start)

                start = next_start

    return chunks